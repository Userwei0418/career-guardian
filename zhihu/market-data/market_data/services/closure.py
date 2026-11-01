"""Close jobs that a channel no longer lists, conservatively.

A job is only closed when its posting is missing from at least
``MISS_THRESHOLD`` *complete* listings of the same channel. A listing counts as
complete only when the task succeeded (not partial/throttled), ran in full mode,
had no failed records, finished discovery and did not hit its ``max_records``
cap. A run where most known postings vanish at once is treated as a broken
listing and closes nothing.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

MISS_THRESHOLD = 2
MAX_VANISHED_RATIO = 0.5
COMPLETE_FLAG = "complete_listing"


def is_complete_listing(task) -> bool:
    if task.status != "succeeded" or (task.collection_mode or "full") != "full":
        return False
    if task.failed_records:
        return False
    snapshot = task.progress_snapshot or {}
    if snapshot.get("throttled"):
        return False
    discovery = (snapshot.get("stages") or {}).get("job_discovery") or {}
    if discovery.get("continuing"):
        return False
    cap = (task.run_options or {}).get("max_records")
    seen = task.records_seen or 0
    if cap is not None and seen >= int(cap):
        return False
    return seen > 0


def mark_complete_listing(task) -> bool:
    complete = is_complete_listing(task)
    snapshot = dict(task.progress_snapshot or {})
    snapshot[COMPLETE_FLAG] = complete
    task.progress_snapshot = snapshot
    return complete


def missing_postings(raw_session: Session, source_id: int, task) -> tuple[list[int], dict]:
    """Raw record ids whose posting missed >= MISS_THRESHOLD complete listings."""

    from market_data.models.raw import CrawlTask, RawRecord

    started: datetime = task.started_at
    complete_starts = sorted(
        t.started_at
        for t in raw_session.scalars(
            select(CrawlTask).where(CrawlTask.source_id == source_id, CrawlTask.status == "succeeded")
        )
        if t.started_at is not None and (t.progress_snapshot or {}).get(COMPLETE_FLAG)
    )
    postings: dict[str, list] = defaultdict(list)
    for raw_id, external_id, url, last_seen in raw_session.execute(
        select(RawRecord.id, RawRecord.external_id, RawRecord.source_url, RawRecord.last_seen_at).where(
            RawRecord.source_id == source_id
        )
    ):
        postings[external_id or url or f"raw:{raw_id}"].append((raw_id, last_seen))
    stats = {"postings": len(postings), "vanished": 0, "candidates": 0, "guard": None}
    candidates: list[int] = []
    vanished = 0
    for rows in postings.values():
        last_seen = max(seen for _, seen in rows if seen is not None) if any(s for _, s in rows) else None
        if last_seen is None or last_seen >= started:
            continue
        vanished += 1
        misses = sum(1 for start in complete_starts if start > last_seen)
        if misses >= MISS_THRESHOLD:
            candidates.extend(raw_id for raw_id, _ in rows)
    stats["vanished"] = vanished
    if postings and vanished / len(postings) > MAX_VANISHED_RATIO:
        stats["guard"] = "too_many_vanished"
        return [], stats
    stats["candidates"] = len(candidates)
    return candidates, stats


def close_jobs_for_raw(core_session: Session, source_id: int, raw_ids: list[int], seen_since: datetime) -> int:
    from market_data.models.core import Job, JobSource

    if not raw_ids:
        return 0
    closed = 0
    job_ids = set(
        core_session.scalars(
            select(JobSource.job_id).where(
                JobSource.data_source_id == source_id,
                JobSource.provenance_type == "live_raw",
                JobSource.raw_record_id.in_(raw_ids),
            )
        )
    )
    for job in core_session.scalars(select(Job).where(Job.id.in_(job_ids))) if job_ids else []:
        if job.status in {"closed", "deleted"}:
            continue
        # Still listed by another channel during this run: keep it open.
        if job.last_seen_at is not None and job.last_seen_at >= seen_since:
            continue
        job.status = "closed"
        closed += 1
    core_session.commit()
    return closed


def apply_closure(raw_session: Session, core_session: Session, source, task) -> dict:
    if not mark_complete_listing(task):
        return {"complete": False, "closed": 0}
    raw_session.flush()
    raw_ids, stats = missing_postings(raw_session, source.id, task)
    stats["complete"] = True
    stats["closed"] = close_jobs_for_raw(core_session, source.id, raw_ids, task.started_at)
    return stats
