"""Offline pipeline and CLI preservation checks; never read repository data."""

from contextlib import nullcontext
from unittest.mock import Mock

import pytest

from screen_watch import pipeline
from screen_watch import __main__ as cli


@pytest.fixture
def isolated(monkeypatch):
    monkeypatch.setattr(pipeline.C, "tickers", lambda: ["SYNTH"])
    writes = Mock()
    monkeypatch.setattr(pipeline.storage, "write_stocks", writes.write_stocks)
    monkeypatch.setattr(pipeline.storage, "refresh_lock", nullcontext)
    monkeypatch.setattr(pipeline.storage, "load_notify_state", lambda: {"topIds": ["PREVIOUS"]})
    monkeypatch.setattr(pipeline.storage, "save_notify_state", writes.save_notify_state)
    monkeypatch.setattr(pipeline, "NOTIFIERS", {"telegram": writes.notify})
    return writes


@pytest.mark.parametrize("rows", [[], [{"ticker": "SYNTH", "pe": None, "pb": None, "dividend_yield": None}]])
def test_unusable_refresh_preserves_snapshot_and_notification_state(isolated, rows):
    with pytest.raises(RuntimeError, match="fundamentals"):
        pipeline.run(rows=rows)
    isolated.write_stocks.assert_not_called()
    isolated.save_notify_state.assert_not_called()
    isolated.notify.assert_not_called()


def test_cli_reports_unsuccessful_refresh(isolated, monkeypatch, caplog):
    monkeypatch.setattr(cli, "run", lambda **kwargs: pipeline.run(rows=[{"ticker": "SYNTH"}], **kwargs))
    assert cli.main(["--no-notify"]) == 1
    assert "run failed" in caplog.text
    isolated.write_stocks.assert_not_called()


def test_usable_refresh_still_writes_and_notifies(isolated):
    isolated.notify.return_value = True
    result = pipeline.run(rows=[{"ticker": "SYNTH", "pe": 10}])
    assert result["scored"] == 1
    assert result["notified"] is True
    assert result["new_top"] == ["SYNTH"]
    isolated.write_stocks.assert_called_once()
    assert isolated.save_notify_state.call_args.args[0]["channels"]["telegram"]["acknowledgedIds"] == ["SYNTH"]
    isolated.notify.assert_called_once()
