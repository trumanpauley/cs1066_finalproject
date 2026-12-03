"""Save and load each user's pitcher profile in Supabase.

Table: ``public.pitcher_profiles`` (see supabase/schema.sql). Row-level
security limits every query to the signed-in user's own row, using the
user's session on the per-visitor client from ``pitchiq.auth``.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

import streamlit as st

from pitchiq.auth import AuthUser, get_client
from pitchiq.config import THROWING_HANDS

TABLE = "pitcher_profiles"
ERROR_KEY = "profile_sync_error"
_LOADED_KEY = "_profile_loaded"

MAX_PITCHES = 20
MAX_TEXT = 5000

_TEXT_FIELDS = ("pitcher_name", "strengths", "weaknesses", "preferences")


class ProfileStoreError(Exception):
    """A storage problem; the message is safe to show the user."""


# ------------------------------------------------------- (de)serialization

def _text(value: Any) -> str:
    return str(value or "")[:MAX_TEXT]


def _num(value: Any, cast, default):
    try:
        return cast(value)
    except (TypeError, ValueError):
        return default


def clean_arsenal(raw: Any) -> list[dict]:
    """Coerce an arsenal to well-typed pitch dicts, dropping invalid entries."""
    if not isinstance(raw, list):
        return []
    pitches: list[dict] = []
    for item in raw[:MAX_PITCHES]:
        if not isinstance(item, Mapping):
            continue
        name = _text(item.get("pitch")).strip()
        if not name:
            continue
        pitches.append(
            {
                "pitch": name,
                "velo_low": _num(item.get("velo_low"), int, 0),
                "velo_high": _num(item.get("velo_high"), int, 0),
                "usage_pct": _num(item.get("usage_pct"), int, 0),
                "ivb": _num(item.get("ivb"), float, 0.0),
                "hb": _num(item.get("hb"), float, 0.0),
                "notes": _text(item.get("notes")),
            }
        )
    return pitches


def state_to_row(state: Mapping, user_id: str) -> dict:
    """Build the database row from session state."""
    hand = state.get("throwing_hand")
    row = {
        "user_id": user_id,
        "throwing_hand": hand if hand in THROWING_HANDS else None,
        "arsenal": clean_arsenal(state.get("arsenal")),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    for field in _TEXT_FIELDS:
        row[field] = _text(state.get(field))
    return row


def row_to_state(row: Mapping) -> dict:
    """Turn a database row into session-state values (validated)."""
    hand = row.get("throwing_hand")
    values = {
        "throwing_hand": hand if hand in THROWING_HANDS else None,
        "arsenal": clean_arsenal(row.get("arsenal")),
    }
    for field in _TEXT_FIELDS:
        values[field] = _text(row.get(field))
    return values


# ----------------------------------------------------------------- database

def _friendly(exc: Exception) -> str:
    text = str(exc)
    if "PGRST205" in text or "does not exist" in text:
        return (
            "The pitcher_profiles table doesn't exist yet. Run "
            "supabase/schema.sql in your Supabase SQL editor."
        )
    return "Couldn't reach your saved profile. Try again in a moment."


def load_profile(user: AuthUser) -> dict | None:
    """Return the user's saved profile as session-state values, or None."""
    try:
        resp = (
            get_client()
            .table(TABLE)
            .select("*")
            .eq("user_id", user.id)
            .limit(1)
            .execute()
        )
    except Exception as exc:
        raise ProfileStoreError(_friendly(exc)) from exc
    rows = resp.data or []
    return row_to_state(rows[0]) if rows else None


def save_profile(user: AuthUser) -> None:
    """Upsert the current session's profile to the user's account."""
    row = state_to_row(st.session_state, user.id)
    try:
        get_client().table(TABLE).upsert(row, on_conflict="user_id").execute()
    except Exception as exc:
        raise ProfileStoreError(_friendly(exc)) from exc
    st.session_state.pop(ERROR_KEY, None)


def load_profile_once(user: AuthUser) -> None:
    """Fill session state from the saved profile, once per sign-in.

    Must run before the profile widgets are created in a script run.
    A failure is recorded in ``ERROR_KEY`` for the UI instead of crashing.
    """
    if st.session_state.get(_LOADED_KEY):
        return
    st.session_state[_LOADED_KEY] = True  # set first: never retry on every rerun
    try:
        saved = load_profile(user)
    except ProfileStoreError as err:
        st.session_state[ERROR_KEY] = str(err)
        return
    if saved:
        st.session_state.update(saved)
        st.session_state["profile_saved"] = True
