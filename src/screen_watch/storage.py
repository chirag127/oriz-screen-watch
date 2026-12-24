"""git-as-DB persistence — all state lives in data/*.json, committed each run.

  data/stocks.json          latest scored universe + meta (site contract)
  data/history/<date>.json  daily append-only snapshot (audit + charts)
  data/notify-state.json    observed topIds + per-channel delivery acknowledgments

Pure helpers (detect_new_top) are backend-free + unit-tested directly.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from . import config as C

log = logging.getLogger("screen_watch")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def data_dir() -> Path:
    d = C._repo_root() / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load(name: str, default):
    f = data_dir() / name
    if not f.exists():
        return default
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        log.warning("could not read %s: %s", name, e)
        return default


def _write(name: str, payload) -> None:
    f = data_dir() / name
    f.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    fd, name = tempfile.mkstemp(prefix=f".{f.name}.", suffix=".tmp", dir=f.parent)
    os.close(fd)
    temporary = Path(name)
    try:
        temporary.write_text(text, encoding="utf-8")
        with temporary.open("r+b") as stream:
            os.fsync(stream.fileno())
        os.replace(temporary, f)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def refresh_lock():
    """Reject overlapping local refreshes; OS locks are released even on exit."""
    with (data_dir() / ".refresh.lock").open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            stream.seek(0, os.SEEK_END)
            if stream.tell() == 0:
                stream.write(b"\0")
                stream.flush()
            stream.seek(0)
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError("another screen-watch refresh is running") from exc
        else:
            import fcntl
            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError("another screen-watch refresh is running") from exc
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

def write_stocks(scored: list[dict]) -> str:
    """stocks.json = latest ranked universe (+ ts). Also append a daily history
    snapshot. Returns the run timestamp."""
    ts = _now_iso()
    _write("stocks.json", {"ts": ts, "count": len(scored), "stocks": scored})
    day = ts[:10]
    _write(f"history/{day}.json", {"ts": ts, "stocks": scored})
    log.info("wrote stocks.json + history/%s.json (%d stocks)", day, len(scored))
    return ts


def load_notify_state() -> dict:
    return _load("notify-state.json", {"topIds": [], "notifiedAt": None})


def save_notify_state(state: dict) -> None:
    _write("notify-state.json", state)


def detect_new_top(scored: list[dict], prev_top_ids, top_n: int) -> tuple[list[dict], set[str]]:
    """Stocks whose rank is now within top-N and were NOT in the previous top set
    ("newly cheap"). Returns (new-entrant rows, current top-N id set)."""
    prev = prev_top_ids if isinstance(prev_top_ids, set) else {str(x) for x in (prev_top_ids or [])}
    current_top = [s for s in scored if s.get("rank") and s["rank"] <= top_n]
    current_ids = {s["ticker"] for s in current_top}
    new_rows = [s for s in current_top if s["ticker"] not in prev]
    return new_rows, current_ids
