"""Pipeline: fetch screener.in fundamentals -> compute value scores + rank ->
write data/*.json (git-as-DB) -> notify on stocks NEWLY entering the top-N.
"""

from __future__ import annotations

import logging

from . import config as C
from . import storage
from .notify.channels import notify_new_top
from .scorer import score
from .sources.screener import fetch_fundamentals

log = logging.getLogger("screen_watch")
NOTIFIERS = {"telegram": notify_new_top}


def run(with_notify: bool = True, rows: list[dict] | None = None) -> dict:
    """One scrape cycle. `rows` (pre-fetched parsed fundamentals) is for tests;
    None => live fetch. Returns a summary dict."""
    universe = C.tickers()
    if rows is None:
        rows = fetch_fundamentals(universe)
    if not rows:
        raise RuntimeError("no fundamentals fetched; previous data retained")

    scored = score(rows)
    if not scored:
        raise RuntimeError("no usable fundamentals scored; previous data retained")

    with storage.refresh_lock():
        ts = storage.write_stocks(scored)
        prev = storage.load_notify_state()
        new_rows, current_ids = storage.detect_new_top(scored, prev.get("topIds"), C.NOTIFY_TOP_N)
        log.info("top-%d: %d stocks (%d newly cheap)", C.NOTIFY_TOP_N, len(current_ids), len(new_rows))

        state = dict(prev)
        if state.get("version") != 2:
            # Legacy topIds tracked observations, not confirmed delivery. Keep the
            # original record but never infer that a notification was received.
            state["legacyState"] = dict(prev)
            state["channels"] = {}
            state["version"] = 2
        channels = {name: dict(value) for name, value in state.get("channels", {}).items()}
        for name in NOTIFIERS:
            channels.setdefault(name, {})
        for channel in channels.values():
            channel["acknowledgedIds"] = sorted(set(channel.get("acknowledgedIds", [])) & current_ids)
        state.update(topIds=sorted(current_ids), channels=channels, updatedAt=ts)
        storage.save_notify_state(state)

        notified = False
        if with_notify:
            for name, send in NOTIFIERS.items():
                acknowledged = set(channels[name]["acknowledgedIds"])
                pending = [s for s in scored if s["ticker"] in current_ids - acknowledged]
                if pending and send(pending, C.NOTIFY_TOP_N) is True:
                    channels[name].update(acknowledgedIds=sorted(current_ids), notifiedAt=ts)
                    # Persist each confirmed channel independently so a later
                    # channel failure cannot erase a successful acknowledgment.
                    storage.save_notify_state(state)
                    notified = True

        return {
            "scored": len(scored),
            "universe": len(universe),
            "top_n": C.NOTIFY_TOP_N,
            "new_top": [s["ticker"] for s in new_rows],
            "notified": notified,
        }
