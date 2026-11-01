from __future__ import annotations

import hashlib
import json
from typing import Any


COLLECTOR_ONLY_KEYS = {
    "_record_index",
    "_source_url",
    "_detail_warning",
    "_detail_capture_mode",
    "_detail_strategy",
    "_detail_selector",
    "_detail_navigation",
}


def _business_value(value: Any) -> Any:
    """Remove collector-only fields before comparing one upstream job over time."""

    if isinstance(value, dict):
        return {
            str(key): _business_value(item)
            for key, item in sorted(value.items(), key=lambda pair: str(pair[0]))
            if str(key) not in COLLECTOR_ONLY_KEYS
        }
    if isinstance(value, list):
        return [_business_value(item) for item in value]
    return value


def business_payload_hash(payload: Any) -> str:
    content = json.dumps(
        _business_value(payload),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    ).encode("utf-8")
    return hashlib.sha256(content).hexdigest()


POSTING_ID_PARAMS = ("postid", "jobid", "positionid", "job_id", "position_id", "jid", "pid")


def posting_key(url: str | None) -> str | None:
    """Stable identity of one posting across channels: host + path + posting-id param.

    Several channels (e.g. 一汽 campus projects) list the same ATS posting with
    different extra query params; the posting id is only unique inside one
    tenant path, so the path is part of the key.
    """

    if not url:
        return None
    from urllib.parse import parse_qsl, urlsplit

    parts = urlsplit(url.strip())
    if not parts.netloc:
        return None
    base = f"{parts.netloc.lower()}{parts.path.rstrip('/')}"
    params = {key.lower(): value for key, value in parse_qsl(parts.query) if value}
    for name in POSTING_ID_PARAMS:
        if name in params:
            return f"{base}#{name}={params[name]}"
    kept = sorted((key, value) for key, value in params.items() if not key.startswith("utm_"))
    return base + ("?" + "&".join(f"{key}={value}" for key, value in kept) if kept else "")
