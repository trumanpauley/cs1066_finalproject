"""Profile persistence tests with a stubbed Supabase client (no network)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from pitchiq import profile_store as ps
from pitchiq.auth import AuthUser

USER = AuthUser(id="user-1", email="a@b.co")

PITCH = {
    "pitch": "Slider", "velo_low": 80, "velo_high": 84, "usage_pct": 30,
    "ivb": 1.5, "hb": -4.0, "notes": "late bite",
}


class FakeTable:
    def __init__(self, rows=None, error=None):
        self.rows, self.error = rows or [], error
        self.upserted = None
        self.filters = []

    def select(self, *_):
        return self

    def eq(self, col, val):
        self.filters.append((col, val))
        return self

    def limit(self, _):
        return self

    def upsert(self, row, on_conflict=None):
        self.upserted = (row, on_conflict)
        return self

    def execute(self):
        if self.error:
            raise self.error
        return SimpleNamespace(data=self.rows)


@pytest.fixture
def env(monkeypatch):
    state: dict = {}
    table = FakeTable()
    client = SimpleNamespace(table=lambda name: table)
    monkeypatch.setattr(ps, "st", SimpleNamespace(session_state=state))
    monkeypatch.setattr(ps, "get_client", lambda: client)
    return SimpleNamespace(state=state, table=table)


def test_round_trip_preserves_profile():
    state = {
        "throwing_hand": "Left (LHP)", "arsenal": [PITCH], "pitcher_name": "Sam",
        "strengths": "s", "weaknesses": "w", "preferences": "p",
    }
    row = ps.state_to_row(state, "user-1")
    assert row["user_id"] == "user-1"
    restored = ps.row_to_state(row)
    assert restored["arsenal"] == [PITCH]
    assert restored["throwing_hand"] == "Left (LHP)"
    assert restored["pitcher_name"] == "Sam"


def test_clean_arsenal_drops_junk_and_coerces_types():
    raw = [
        PITCH,
        "not a dict",
        {"pitch": "   "},
        {"pitch": "Cutter", "velo_low": "88", "usage_pct": "oops", "hb": None},
    ]
    cleaned = ps.clean_arsenal(raw)
    assert [p["pitch"] for p in cleaned] == ["Slider", "Cutter"]
    assert cleaned[1]["velo_low"] == 88
    assert cleaned[1]["usage_pct"] == 0
    assert cleaned[1]["hb"] == 0.0
    assert ps.clean_arsenal("garbage") == []


def test_clean_arsenal_caps_size_and_text():
    many = [dict(PITCH, pitch=f"P{i}") for i in range(ps.MAX_PITCHES + 10)]
    assert len(ps.clean_arsenal(many)) == ps.MAX_PITCHES
    long_note = ps.clean_arsenal([dict(PITCH, notes="x" * 99999)])
    assert len(long_note[0]["notes"]) == ps.MAX_TEXT


def test_invalid_hand_becomes_none():
    assert ps.row_to_state({"throwing_hand": "Ambidextrous"})["throwing_hand"] is None
    assert ps.state_to_row({"throwing_hand": "nope"}, "u")["throwing_hand"] is None


def test_save_upserts_own_row(env):
    env.state.update(throwing_hand="Right (RHP)", arsenal=[PITCH], pitcher_name="Sam")
    env.state[ps.ERROR_KEY] = "old error"
    ps.save_profile(USER)
    row, conflict = env.table.upserted
    assert conflict == "user_id"
    assert row["user_id"] == "user-1"
    assert row["arsenal"] == [PITCH]
    assert ps.ERROR_KEY not in env.state


def test_save_failure_raises_friendly_error(env):
    env.table.error = RuntimeError("secret internal detail")
    with pytest.raises(ps.ProfileStoreError) as err:
        ps.save_profile(USER)
    assert "secret internal detail" not in str(err.value)


def test_missing_table_gives_setup_hint(env):
    env.table.error = RuntimeError("PGRST205 Could not find the table")
    with pytest.raises(ps.ProfileStoreError) as err:
        ps.load_profile(USER)
    assert "schema.sql" in str(err.value)


def test_load_filters_by_user_and_handles_no_row(env):
    assert ps.load_profile(USER) is None
    assert ("user_id", "user-1") in env.table.filters


def test_load_once_populates_state_a_single_time(env):
    env.table.rows = [dict(throwing_hand="Right (RHP)", arsenal=[PITCH], pitcher_name="Sam")]
    ps.load_profile_once(USER)
    assert env.state["pitcher_name"] == "Sam"
    assert env.state["profile_saved"] is True
    # User edits, then a rerun happens: must NOT overwrite with saved data.
    env.state["pitcher_name"] = "Edited"
    ps.load_profile_once(USER)
    assert env.state["pitcher_name"] == "Edited"


def test_load_once_records_error_without_crashing_or_retrying(env):
    env.table.error = RuntimeError("PGRST205")
    ps.load_profile_once(USER)
    assert "schema.sql" in env.state[ps.ERROR_KEY]
    env.table.error = None
    env.table.rows = [dict(pitcher_name="Late")]
    ps.load_profile_once(USER)  # already attempted this session
    assert "pitcher_name" not in env.state
