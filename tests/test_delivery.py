"""Synthetic acknowledgment cycles; no providers or repository data are used."""

import importlib
from unittest.mock import Mock

import pytest

from screen_watch import pipeline, storage


def harness(monkeypatch, tmp_path, channels):
    monkeypatch.setattr(pipeline.C, "tickers", lambda: ["SYNTH"])
    monkeypatch.setattr(storage, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "NOTIFIERS", channels)
    return [{"ticker": "SYNTH", "pe": 10}]


def test_failed_delivery_retries_then_deduplicates(monkeypatch, tmp_path):
    sender = Mock(side_effect=[False, True])
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    pipeline.run(rows=rows)
    pipeline.run(rows=rows)
    pipeline.run(rows=rows)
    assert sender.call_count == 2
    state = storage.load_notify_state()
    assert state["topIds"] == ["SYNTH"]
    assert state["channels"]["telegram"]["acknowledgedIds"] == ["SYNTH"]


def test_partial_channels_retry_only_unacknowledged(monkeypatch, tmp_path):
    telegram = Mock(return_value=True)
    other = Mock(side_effect=[False, True])
    rows = harness(monkeypatch, tmp_path, {"telegram": telegram, "synthetic": other})
    pipeline.run(rows=rows)
    pipeline.run(rows=rows)
    pipeline.run(rows=rows)
    assert telegram.call_count == 1
    assert other.call_count == 2


def test_no_notify_records_observation_without_acknowledging(monkeypatch, tmp_path):
    sender = Mock(return_value=True)
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    pipeline.run(rows=rows, with_notify=False)
    sender.assert_not_called()
    state = storage.load_notify_state()
    assert state["topIds"] == ["SYNTH"]
    assert state["channels"]["telegram"]["acknowledgedIds"] == []
    pipeline.run(rows=rows)
    sender.assert_called_once()


def test_legacy_state_is_preserved_without_inventing_acknowledgments(monkeypatch, tmp_path):
    sender = Mock(return_value=True)
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    legacy = {"topIds": ["SYNTH"], "notifiedAt": "legacy-time", "updatedAt": "legacy-time"}
    storage._write("notify-state.json", legacy)
    pipeline.run(rows=rows, with_notify=False)
    migrated = storage.load_notify_state()
    assert migrated["version"] == 2
    assert migrated["legacyState"] == legacy
    assert migrated["channels"]["telegram"]["acknowledgedIds"] == []
    pipeline.run(rows=rows)
    sender.assert_called_once()


def test_leaving_top_resets_delivery_episode(monkeypatch, tmp_path):
    sender = Mock(return_value=True)
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    pipeline.run(rows=rows)
    pipeline.run(rows=[{"ticker": "OTHER", "pe": 10}], with_notify=False)
    pipeline.run(rows=rows)
    assert sender.call_count == 2


def test_restart_reads_acknowledgment_without_resending(monkeypatch, tmp_path):
    sender = Mock(return_value=True)
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    pipeline.run(rows=rows)
    importlib.reload(pipeline)
    monkeypatch.setattr(pipeline, "NOTIFIERS", {"telegram": sender})
    pipeline.run(rows=rows)
    sender.assert_called_once()


def test_overlapping_refresh_is_rejected_without_losing_state(monkeypatch, tmp_path):
    sender = Mock(return_value=True)
    rows = harness(monkeypatch, tmp_path, {"telegram": sender})
    pipeline.run(rows=rows)
    previous = (tmp_path / "notify-state.json").read_bytes()
    with storage.refresh_lock():
        with pytest.raises(RuntimeError, match="another screen-watch refresh"):
            pipeline.run(rows=[{"ticker": "OTHER", "pe": 10}])
    assert (tmp_path / "notify-state.json").read_bytes() == previous
    pipeline.run(rows=rows)
    sender.assert_called_once()
