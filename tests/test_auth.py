"""Auth logic tests with a stubbed Supabase client (no network, no keys)."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from pitchiq import auth


class FakeAuth:
    def __init__(self):
        self.signed_out = False
        self.sign_in_result = SimpleNamespace(user=SimpleNamespace(id="u1", email="a@b.co"))
        self.sign_up_result = SimpleNamespace(
            user=SimpleNamespace(id="u2", email="n@b.co", identities=[object()]),
            session=object(),
        )
        self.raise_on_sign_in = False

    def sign_in_with_password(self, creds):
        if self.raise_on_sign_in:
            raise RuntimeError("Invalid login credentials")
        self.last_creds = creds
        return self.sign_in_result

    def sign_up(self, creds):
        self.last_creds = creds
        return self.sign_up_result

    def sign_out(self):
        self.signed_out = True


@pytest.fixture
def fake(monkeypatch):
    client = SimpleNamespace(auth=FakeAuth())
    state: dict = {}
    monkeypatch.setattr(auth, "st", SimpleNamespace(session_state=state, secrets={}))
    monkeypatch.setattr(auth, "_get_client", lambda: client)
    client.state = state
    return client


def test_sign_in_stores_user_and_normalizes_email(fake):
    user = auth.sign_in("  A@B.co ", "pw")
    assert user == auth.AuthUser(id="u1", email="a@b.co")
    assert auth.current_user() == user
    assert fake.auth.last_creds["email"] == "a@b.co"


def test_sign_in_failure_is_generic_and_stores_nothing(fake):
    fake.auth.raise_on_sign_in = True
    with pytest.raises(auth.AuthError) as err:
        auth.sign_in("a@b.co", "wrong")
    assert "Invalid login credentials" not in str(err.value)
    assert auth.current_user() is None


@pytest.mark.parametrize("email,pw", [("", "x"), ("a@b.co", ""), ("not-an-email", "x")])
def test_sign_in_rejects_bad_input(fake, email, pw):
    with pytest.raises(auth.AuthError):
        auth.sign_in(email, pw)


def test_sign_up_with_session_signs_in(fake):
    assert auth.sign_up("n@b.co", "longenough") == "signed_in"
    assert auth.current_user().email == "n@b.co"


def test_sign_up_needing_confirmation_does_not_sign_in(fake):
    fake.auth.sign_up_result = SimpleNamespace(
        user=SimpleNamespace(id="u2", email="n@b.co", identities=[object()]),
        session=None,
    )
    assert auth.sign_up("n@b.co", "longenough") == "confirm_email"
    assert auth.current_user() is None


def test_sign_up_existing_account_is_rejected(fake):
    fake.auth.sign_up_result = SimpleNamespace(
        user=SimpleNamespace(id="x", email="n@b.co", identities=[]), session=None
    )
    with pytest.raises(auth.AuthError):
        auth.sign_up("n@b.co", "longenough")


def test_sign_up_short_password_rejected(fake):
    with pytest.raises(auth.AuthError):
        auth.sign_up("n@b.co", "short")


def test_sign_out_wipes_all_session_state(fake):
    auth.sign_in("a@b.co", "pw")
    fake.state["_supabase_client"] = fake
    fake.state["chat_history"] = [{"role": "user", "content": "private"}]
    auth.sign_out()
    assert fake.state == {}
    assert fake.auth.signed_out is True


def test_supabase_configured_reads_env(monkeypatch):
    monkeypatch.setattr(auth, "st", SimpleNamespace(session_state={}, secrets={}))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    assert auth.supabase_configured() is False
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "key")
    assert auth.supabase_configured() is True
