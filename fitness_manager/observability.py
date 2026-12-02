"""Privacy-preserving execution traces for operational observability.

This module stores decision metadata and evidence pointers only. It deliberately
rejects free-form message text, prompts, transcripts, credentials and health data.
"""
from __future__ import annotations

import json
import re
import secrets
from datetime import datetime, timezone
from typing import Any

STATUSES = {"PASS", "FAIL", "BLOCKED", "SKIPPED", "NOT_RUN", "NOT_APPLICABLE"}
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_REASON = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_SAFE_VALUE = re.compile(r"^[A-Za-z0-9_.:/+-]{1,80}$")

# Only these non-content fields may be persisted in details_json.
_SAFE_DETAIL_KEYS = {
    "payload_type", "source", "message_kind", "message_chars",
    "audio_bytes", "audio_duration_sec", "transcript_chars",
    "candidate_type", "duplicate", "record_id", "http_status",
    "output_chars", "attempt", "model", "exception_type",
    "offset_advanced", "result_count", "contract_version",
}


def new_run_id(prefix: str = "fm") -> str:
    """Create a non-identifying correlation ID for one bounded operation."""
    if not _NAME.fullmatch(prefix):
        raise ValueError("prefix de run_id inválido")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    return f"{prefix}-{stamp}-{secrets.token_hex(4)}"


def _safe_details(details: dict[str, Any] | None) -> str:
    safe: dict[str, Any] = {}
    for key, value in (details or {}).items():
        if key not in _SAFE_DETAIL_KEYS:
            continue
        if isinstance(value, bool):
            safe[key] = value
        elif isinstance(value, int):
            safe[key] = value
        elif isinstance(value, float):
            # Avoid NaN/Infinity in JSON and SQLite reports.
            if value == value and abs(value) != float("inf"):
                safe[key] = round(value, 4)
        elif isinstance(value, str):
            candidate = value.strip()[:80]
            if _SAFE_VALUE.fullmatch(candidate):
                safe[key] = candidate
    return json.dumps(safe, ensure_ascii=True, separators=(",", ":"))


def record_execution_event(
    conn,
    *,
    run_id: str,
    component: str,
    action: str,
    status: str,
    reason_code: str | None = None,
    duration_ms: int | None = None,
    details: dict[str, Any] | None = None,
) -> int:
    """Append one event. Free-form content and unknown detail keys are discarded."""
    if not isinstance(run_id, str) or not 8 <= len(run_id) <= 96 or not _SAFE_VALUE.fullmatch(run_id):
        raise ValueError("run_id inválido")
    if not isinstance(component, str) or not _NAME.fullmatch(component):
        raise ValueError("component inválido")
    if not isinstance(action, str) or not _NAME.fullmatch(action):
        raise ValueError("action inválida")
    if status not in STATUSES:
        raise ValueError("status inválido")
    if reason_code is not None and (not isinstance(reason_code, str) or not _REASON.fullmatch(reason_code)):
        raise ValueError("reason_code inválido")
    if duration_ms is not None and (isinstance(duration_ms, bool) or not isinstance(duration_ms, int) or duration_ms < 0):
        raise ValueError("duration_ms deve ser inteiro >= 0")
    safe_details = dict(details or {})
    safe_details["contract_version"] = "fitness.execution-event.v1"
    cur = conn.execute(
        """INSERT INTO execution_events
           (run_id,component,action,status,reason_code,duration_ms,details_json)
           VALUES(?,?,?,?,?,?,?)""",
        (run_id, component, action, status, reason_code, duration_ms, _safe_details(safe_details)),
    )
    return int(cur.lastrowid)
