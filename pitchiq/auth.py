"""Supabase authentication for PitchIQ (email + password).

Usage (see app.py):

    user = require_login()      # shows the login screen and stops until signed in
    render_account_sidebar(user)

Design notes
- The Supabase client keeps the signed-in user's session, so it is stored in
  *each visitor's* ``st.session_state``. Never cache it with
  ``st.cache_resource`` -- that would share one login between all visitors.
- Only the public **anon** key is used here. The service-role key must never
  be put in this app or in git.
- Streamlit session state lives in server memory, so a browser refresh signs
  the user out. Persisting across refreshes needs cookie storage (future work).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

import streamlit as st

MIN_PASSWORD_LENGTH = 8

_CLIENT_KEY = "_supabase_client"
_USER_KEY = "auth_user"
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuthError(Exception):
    """A problem to show the user (message is safe to display)."""


@dataclass(frozen=True)
class AuthUser:
    id: str
    email: str


# ---------------------------------------------------------------- settings

def _read_setting(name: str) -> str | None:
    """Read from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name)
    except Exception:  # no secrets file configured
        value = None
    return value or os.environ.get(name)


def supabase_configured() -> bool:
    return bool(_read_setting("SUPABASE_URL") and _read_setting("SUPABASE_ANON_KEY"))


def _get_client():
    """Return this visitor's Supabase client, creating it on first use."""
    client = st.session_state.get(_CLIENT_KEY)
    if client is None:
        from supabase import create_client  # lazy: keeps imports light for tests

        client = create_client(
            _read_setting("SUPABASE_URL"), _read_setting("SUPABASE_ANON_KEY")
        )
        st.session_state[_CLIENT_KEY] = client
    return client


def get_client():
    """Public accessor for this visitor's (signed-in) Supabase client."""
    return _get_client()


# ------------------------------------------------------------ session state

def current_user() -> AuthUser | None:
    return st.session_state.get(_USER_KEY)


def _store_user(user) -> AuthUser:
    auth_user = AuthUser(id=str(user.id), email=str(user.email))
    st.session_state[_USER_KEY] = auth_user
    return auth_user


# ---------------------------------------------------------------- actions

def _clean_credentials(email: str, password: str) -> tuple[str, str]:
    email = (email or "").strip().lower()
    if not email or not password:
        raise AuthError("Enter your email and password.")
    if not _EMAIL_RE.match(email):
        raise AuthError("That doesn't look like a valid email address.")
    return email, password


def sign_in(email: str, password: str) -> AuthUser:
    email, password = _clean_credentials(email, password)
    try:
        resp = _get_client().auth.sign_in_with_password(
            {"email": email, "password": password}
        )
    except Exception as exc:
        # Deliberately generic: don't reveal whether the email exists.
        raise AuthError(
            "Couldn't sign in. Check your email and password, and confirm "
            "your email if you just signed up."
        ) from exc
    if resp.user is None:
        raise AuthError("Couldn't sign in. Check your email and password.")
    return _store_user(resp.user)


def sign_up(email: str, password: str) -> str:
    """Create an account. Returns ``"signed_in"`` or ``"confirm_email"``."""
    email, password = _clean_credentials(email, password)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AuthError(f"Use a password of at least {MIN_PASSWORD_LENGTH} characters.")
    try:
        resp = _get_client().auth.sign_up({"email": email, "password": password})
    except Exception as exc:
        raise AuthError(f"Couldn't create the account: {exc}") from exc

    user = resp.user
    # With email confirmation on, Supabase answers a repeat sign-up with a
    # placeholder user that has no identities.
    if user is not None and getattr(user, "identities", None) == []:
        raise AuthError("An account with this email may already exist. Try signing in.")
    if resp.session is None or user is None:
        return "confirm_email"
    _store_user(user)
    return "signed_in"


def sign_out() -> None:
    """Sign out and wipe everything held for this visitor.

    Clearing all session state also removes chat history, arsenal and
    uploaded PDFs, so the next person on this session never sees them.
    """
    client = st.session_state.get(_CLIENT_KEY)
    if client is not None:
        try:
            client.auth.sign_out()
        except Exception:
            pass  # local sign-out below still happens
    st.session_state.clear()


# --------------------------------------------------------------------- UI

def _render_setup_help() -> None:
    st.markdown("### Supabase isn't configured yet")
    st.markdown(
        "Add your project's URL and **anon** (public) key, then reload:\n\n"
        "- **Locally:** copy `.streamlit/secrets.toml.example` to "
        "`.streamlit/secrets.toml` and fill it in.\n"
        "- **Deployed:** add `SUPABASE_URL` and `SUPABASE_ANON_KEY` in your "
        "host's secrets / environment settings.\n\n"
        "Both values are in Supabase under **Project Settings → API**."
    )


def render_login() -> None:
    """Centered sign-in / create-account screen."""
    st.markdown(
        '<div class="auth-hero"><h1>⚾ PitchIQ</h1>'
        "<p>Sign in to start scouting.</p></div>",
        unsafe_allow_html=True,
    )
    if not supabase_configured():
        _render_setup_help()
        return

    notice = st.session_state.pop("_auth_notice", None)
    if notice:
        st.success(notice)

    signin_tab, signup_tab = st.tabs(["Sign in", "Create account"])

    with signin_tab:
        with st.form("signin_form"):
            email = st.text_input("Email", key="signin_email")
            password = st.text_input("Password", type="password", key="signin_password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
        if submitted:
            try:
                sign_in(email, password)
            except AuthError as err:
                st.error(str(err))
            else:
                st.rerun()

    with signup_tab:
        with st.form("signup_form"):
            email = st.text_input("Email", key="signup_email")
            password = st.text_input(
                "Password",
                type="password",
                key="signup_password",
                help=f"At least {MIN_PASSWORD_LENGTH} characters.",
            )
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            try:
                outcome = sign_up(email, password)
            except AuthError as err:
                st.error(str(err))
            else:
                if outcome == "signed_in":
                    st.rerun()
                st.success(
                    "Account created. Check your email for a confirmation link, "
                    "then come back and sign in."
                )


def require_login() -> AuthUser:
    """Return the signed-in user, or show the login screen and halt the run."""
    user = current_user()
    if user is not None:
        return user
    render_login()
    st.stop()


def render_account_sidebar(user: AuthUser) -> None:
    with st.sidebar:
        st.caption(f"Signed in as **{user.email}**")
        if st.button("Sign out", key="signout_button", use_container_width=True):
            sign_out()
            st.rerun()
