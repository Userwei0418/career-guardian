from __future__ import annotations

import tempfile
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from market_data.db import CoreBase, RawBase
from market_data.fingerprints import posting_key
from market_data.models.core import Job, JobSource
from market_data.models.raw import CrawlTask, RawRecord
from market_data.services.closure import COMPLETE_FLAG, apply_closure, is_complete_listing

T0 = datetime(2026, 10, 1, 8, 0)
URL = "https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postId={}&postType=campus"


def test_posting_key_ignores_channel_params_but_keeps_tenant():
    a = posting_key("https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postId=abc&postType=campus")
    b = posting_key("https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postType=intern&postId=abc")
    assert a == b
    assert posting_key("https://sc.hotjob.cn/wt/konka/x?postId=abc") != a  # other tenant


def _task(**kw):
    base = dict(status="succeeded", collection_mode="full", failed_records=0, records_seen=50,
                run_options={"max_records": 200}, progress_snapshot={"stages": {"job_discovery": {"continuing": False}}})
    base.update(kw)
    return SimpleNamespace(**base)


def test_complete_listing_rules():
    assert is_complete_listing(_task())
    assert not is_complete_listing(_task(status="partial"))
    assert not is_complete_listing(_task(records_seen=200))  # hit the cap
    assert not is_complete_listing(_task(failed_records=1))
    assert not is_complete_listing(_task(collection_mode="incremental"))
    assert not is_complete_listing(_task(progress_snapshot={"throttled": True}))


class World:
    def __init__(self):
        root = Path(tempfile.mkdtemp())
        self.raw = Session(create_engine(f"sqlite:///{root / 'r.db'}"))
        self.core = Session(create_engine(f"sqlite:///{root / 'c.db'}"))
        RawBase.metadata.create_all(self.raw.get_bind())
        CoreBase.metadata.create_all(self.core.get_bind())
        self.jobs = {}

    def task(self, start, seen=10, **kw):
        t = CrawlTask(task_uid=str(uuid.uuid4()), source_id=1, adapter_type="html", status="succeeded",
                      collection_mode="full", records_seen=seen, run_options={"max_records": 200},
                      progress_snapshot={}, started_at=start, **kw)
        self.raw.add(t)
        self.raw.flush()
        return t

    def posting(self, pid, last_seen, task):
        r = RawRecord(source_id=1, crawl_task_id=task.id, external_id=pid, source_url=URL.format(pid),
                      fetched_at=last_seen, first_seen_at=last_seen, last_seen_at=last_seen, content_type="json",
                      transport_metadata={}, content_hash=pid.ljust(64, "0"), raw_payload={})
        self.raw.add(r)
        self.raw.flush()
        job = Job(company_id=1, identity_key=pid.ljust(64, "x"), title=pid, normalized_title=pid,
                  status="open", last_seen_at=last_seen, first_seen_at=last_seen,
                  gate_policy_version="t", gate_evaluated_at=last_seen)
        self.core.add(job)
        self.core.flush()
        self.core.add(JobSource(job_id=job.id, provenance_type="live_raw", data_source_id=1, raw_record_id=r.id,
                                source_url=URL.format(pid), content_hash="h", fetched_at=last_seen,
                                first_seen_at=last_seen, last_seen_at=last_seen))
        self.core.commit()
        self.jobs[pid] = job
        return r

    def seen(self, raw, when):
        raw.last_seen_at = when
        self.raw.flush()


def _run(w, start, seen_ids):
    t = w.task(start)
    for raw in w.raw.query(RawRecord):
        if raw.external_id in seen_ids:
            w.seen(raw, start + timedelta(minutes=5))
    return apply_closure(w.raw, w.core, SimpleNamespace(id=1), t)


def test_closes_only_after_two_complete_misses_and_respects_guard():
    w = World()
    first = w.task(T0)
    first.progress_snapshot = {COMPLETE_FLAG: True}
    for pid in ["a", "b", "c", "d", "e"]:
        w.posting(pid, T0 + timedelta(minutes=1), first)
    keep = {"a", "b", "c", "d"}
    r1 = _run(w, T0 + timedelta(days=1), keep)  # e missing once
    assert r1["closed"] == 0 and w.jobs["e"].status == "open"
    r2 = _run(w, T0 + timedelta(days=2), keep)  # e missing twice
    assert r2["closed"] == 1
    w.core.refresh(w.jobs["e"])
    assert w.jobs["e"].status == "closed" and w.jobs["a"].status == "open"
    # Broken listing: most postings vanish -> nothing is closed.
    _run(w, T0 + timedelta(days=3), {"a"})
    r4 = _run(w, T0 + timedelta(days=4), {"a"})
    assert r4["guard"] == "too_many_vanished" and r4["closed"] == 0


def test_partial_or_capped_run_never_closes():
    w = World()
    first = w.task(T0)
    first.progress_snapshot = {COMPLETE_FLAG: True}
    w.posting("a", T0, first)
    w.posting("b", T0, first)
    for day in (1, 2, 3):
        t = w.task(T0 + timedelta(days=day), seen=200)  # capped
        w.seen(w.raw.query(RawRecord).filter_by(external_id="a").one(), t.started_at + timedelta(minutes=1))
        assert apply_closure(w.raw, w.core, SimpleNamespace(id=1), t) == {"complete": False, "closed": 0}
    w.core.refresh(w.jobs["b"])
    assert w.jobs["b"].status == "open"


def test_cross_channel_duplicate_matches_same_posting_and_title_only():
    from market_data.services.core import _find_cross_channel_duplicate

    w = World()
    t = w.task(T0)
    w.posting("p1", T0, t)
    other_channel = "https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postType=intern&postId=p1"
    found = _find_cross_channel_duplicate(w.core, SimpleNamespace(source_url=other_channel, normalized_title="p1"))
    assert found is not None and found.id == w.jobs["p1"].id
    assert _find_cross_channel_duplicate(w.core, SimpleNamespace(source_url=other_channel, normalized_title="另一个岗位")) is None
    assert _find_cross_channel_duplicate(
        w.core, SimpleNamespace(source_url="https://faw-zhaopin.hotjob.cn/SU1/pb/posDetail.html?postId=p9", normalized_title="p1")
    ) is None
