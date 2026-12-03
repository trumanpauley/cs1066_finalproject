"""PitchIQ — AI Baseball Scouting Assistant (V0.4: minimal chat UI).

Run with:  streamlit run app.py
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st

from pitchiq.auth import render_account_sidebar, require_login
from pitchiq.config import APP_ICON, APP_NAME, APP_TAGLINE
from pitchiq.profile_store import load_profile_once
from pitchiq.state import init_state
from pitchiq.styles import inject_css
from pitchiq.ui.extracted import render_extracted_data
from pitchiq.ui.pitcher_profile import render_pitcher_profile
from pitchiq.ui.scout import render_scout
from pitchiq.ui.scouting_report import render_scouting_report
from pitchiq.ui.simulator import render_simulator
from pitchiq.ui.uploads import render_uploads

_LOGO_PATH = Path(__file__).parent / "assets" / "logo.svg"


def _scout_page() -> None:
    render_scout()


def _arsenal_page() -> None:
    render_pitcher_profile()


def _simulator_page() -> None:
    render_simulator()


def _library_page() -> None:
    render_uploads()
    st.divider()
    render_extracted_data()
    st.divider()
    render_scouting_report()


def main() -> None:
    st.set_page_config(
        page_title=f"{APP_NAME} — {APP_TAGLINE}",
        page_icon=APP_ICON,
        layout="centered",
        initial_sidebar_state="expanded",
    )
    init_state()
    inject_css()
    # Everything below this line requires a signed-in user.
    user = require_login()
    load_profile_once(user)  # restore the saved profile before any widgets render
    if _LOGO_PATH.exists():
        st.logo(str(_LOGO_PATH), size="large")

    pages = [
        st.Page(_scout_page, title="Scout", icon=":material/stylus_note:",
                url_path="scout", default=True),
        st.Page(_arsenal_page, title="My Arsenal", icon=":material/sports_baseball:",
                url_path="arsenal"),
        st.Page(_simulator_page, title="Pitch Simulator", icon=":material/sports_esports:",
                url_path="simulator"),
        st.Page(_library_page, title="Scouting Library", icon=":material/folder_open:",
                url_path="library"),
    ]
    nav = st.navigation(pages)
    render_account_sidebar(user)
    nav.run()

    st.markdown(
        '<div class="pitchiq-footer">PitchIQ — demo build. Responses are '
        "placeholders; report extraction and AI generation arrive in future "
        "iterations.</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
