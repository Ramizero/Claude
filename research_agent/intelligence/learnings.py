"""
Persistent cache of what Playwright actions work per portal.
Stored in learnings.json next to this package root.
"""

import json
from datetime import date
from pathlib import Path

_LEARNINGS_PATH = Path(__file__).parent.parent / "learnings.json"


def _load() -> dict:
    if _LEARNINGS_PATH.exists():
        try:
            return json.loads(_LEARNINGS_PATH.read_text())
        except json.JSONDecodeError:
            return {}
    return {}


def _save(data: dict):
    _LEARNINGS_PATH.write_text(json.dumps(data, indent=2))


def get(portal_id: str, key: str) -> str | None:
    return _load().get(portal_id, {}).get(key)


def update(portal_id: str, key: str, value: str):
    data = _load()
    entry = data.setdefault(portal_id, {})
    entry[key] = value
    entry["last_verified"] = str(date.today())
    entry["success_count"] = entry.get("success_count", 0) + 1
    _save(data)


def record_success(portal_id: str, key: str, value: str):
    update(portal_id, key, value)


def mark_needs_review(portal_id: str, reason: str):
    data = _load()
    data.setdefault(portal_id, {})["status"] = f"needs_review: {reason}"
    _save(data)
