"""MAVOL30 for held positions: same unit as the live volume, full days only.

Until 2026-12-30 `_enrich_with_mavol30` divided the stored volume by 100, as if
daily_prices held shares. It has held lots (手) since 2026-04-20, so the average
was 100x too small and check_volume_below_mavol30 never fired.
"""
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import data_collector as dc


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "prices.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE daily_prices (code TEXT, date TEXT, volume INTEGER)")
    # 002415, late December 2026: about 400,000 lots a day
    conn.executemany("INSERT INTO daily_prices VALUES ('002415', ?, ?)",
                     [(f"2026-12-{d:02d}", 400_000) for d in range(1, 31)])
    conn.commit()
    conn.close()
    monkeypatch.setattr(dc, "DEFAULT_PRICEDB_PATH", path)


def test_after_the_close_a_quiet_day_is_below_average(db, monkeypatch):
    monkeypatch.setattr(dc, "is_session_open", lambda: False)
    prices = {"002415": {"volume": 306_959}}
    dc._enrich_with_mavol30(prices)
    assert prices["002415"]["mavol30"] == 400_000
    assert prices["002415"]["volume_below_mavol30"] is True


def test_after_the_close_a_busy_day_is_not(db, monkeypatch):
    monkeypatch.setattr(dc, "is_session_open", lambda: False)
    prices = {"002415": {"volume": 510_575}}
    dc._enrich_with_mavol30(prices)
    assert prices["002415"]["volume_below_mavol30"] is False


def test_an_open_session_is_not_judged_whatever_the_source(db, monkeypatch):
    """Half a day against a full-day average would flag nearly every position."""
    monkeypatch.setattr(dc, "is_session_open", lambda: True)
    prices = {"002415": {"volume": 200_000},                      # sina: no average
              "600000": {"volume": 10, "mavol30": 90.0,           # akshare: brings its own
                         "volume_below_mavol30": True}}
    dc._enrich_with_mavol30(prices)
    assert prices == {"002415": {"volume": 200_000}, "600000": {"volume": 10}}
