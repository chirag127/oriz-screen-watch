"""Failure-safe state writes in isolated temporary directories."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from screen_watch import storage


@pytest.fixture
def data(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "data_dir", lambda: tmp_path)
    return tmp_path


def test_partial_write_failure_preserves_previous_state(data, monkeypatch):
    target = data / "notify-state.json"
    previous = '{"topIds": ["PREVIOUS"]}'
    target.write_text(previous, encoding="utf-8")
    original = Path.write_text

    def fail_write(path, text, *args, **kwargs):
        original(path, text[:3], *args, **kwargs)
        raise OSError("synthetic disk failure")

    monkeypatch.setattr(Path, "write_text", fail_write)
    with pytest.raises(OSError, match="synthetic disk failure"):
        storage.save_notify_state({"topIds": ["NEXT"]})
    assert target.read_text(encoding="utf-8") == previous
    assert list(data.iterdir()) == [target]


def test_replace_failure_preserves_state_and_removes_temporary_file(data):
    target = data / "notify-state.json"
    previous = '{"topIds": ["PREVIOUS"]}'
    target.write_text(previous, encoding="utf-8")
    with patch("os.replace", side_effect=OSError("synthetic replace failure")):
        with pytest.raises(OSError, match="synthetic replace failure"):
            storage.save_notify_state({"topIds": ["NEXT"]})
    assert target.read_text(encoding="utf-8") == previous
    assert list(data.iterdir()) == [target]


def test_snapshot_and_notification_callers_write_complete_json(data):
    stocks = [{"ticker": "SYNTH", "rank": 1}]
    timestamp = storage.write_stocks(stocks)
    storage.save_notify_state({"topIds": ["SYNTH"], "updatedAt": timestamp})
    assert json.loads((data / "stocks.json").read_text())["stocks"] == stocks
    assert json.loads((data / "history" / f"{timestamp[:10]}.json").read_text())["stocks"] == stocks
    assert storage.load_notify_state()["topIds"] == ["SYNTH"]
