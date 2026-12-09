import time

import pytest

from time_tracker.database import DBManager


@pytest.fixture
def db(tmp_path):
    return DBManager(db_path=tmp_path / "test.db")


def test_add_client(db):
    client_id = db.add_client("Test Client", "TC-01")
    assert client_id is not None

    timers = db.get_timers()
    assert len(timers) == 1
    assert timers[0]["client_id"] == client_id
    assert timers[0]["client_name"] == "Test Client"


def test_timer_logic(db, monkeypatch):
    db.add_client("Test Client", "TC-01")
    timer_id = db.get_timers()[0]["id"]

    # Start timer at t=100
    current_time = 100.0
    monkeypatch.setattr(time, "time", lambda: current_time)
    db.start_timer(timer_id)

    # Check total minutes after 60 seconds (t=160)
    current_time = 160.0
    assert db.get_total_minutes(timer_id) == 1.0

    # Stop timer at t=220 (2 minutes total)
    current_time = 220.0
    db.stop_timer(timer_id)
    assert db.get_total_minutes(timer_id) == 2.0

    # Start again at t=300, check at t=360 (2 mins from before + 1 min new)
    current_time = 300.0
    db.start_timer(timer_id)
    current_time = 360.0
    assert db.get_total_minutes(timer_id) == 3.0


def test_reset_timer(db, monkeypatch):
    db.add_client("Test Client", "TC-01")
    timer_id = db.get_timers()[0]["id"]

    current_time = 100.0
    monkeypatch.setattr(time, "time", lambda: current_time)
    db.start_timer(timer_id)

    current_time = 160.0
    db.stop_timer(timer_id)
    assert db.get_total_minutes(timer_id) == 1.0

    db.reset_timer(timer_id)
    assert db.get_total_minutes(timer_id) == 0.0


def test_delete_client_removes_client_and_timer(db):
    keep_id = db.add_client("Keep", "KEEP")
    drop_id = db.add_client("Drop", "DROP")

    db.delete_client(drop_id)

    assert [t["client_id"] for t in db.get_timers()] == [keep_id]
    # The tag is free to be reused.
    assert db.add_client("Drop Again", "DROP") is not None
