# ⚾ PitchIQ — AI Baseball Scouting Reports

**CS 1066 Final Project · V0.5 (PDF Extraction)**

PitchIQ is a ChatGPT-style baseball scouting assistant: ask natural-language
questions about hitters ("I throw a four-seam, slider, and changeup — how
should I pitch to their cleanup hitter?") and get a conversational scouting
report built around your arsenal.

**V0.5 scope:** the minimal chat UI plus reliable PDF extraction for three
real report formats. RAG and LLM-generated reports arrive in future
iterations — the code is structured so they plug in without a rewrite.

## Pages

- **Scout** (homepage) — centered chat prompt; ask about any hitter with no
  profile or uploads required. Analysis depth (Quick / Standard / Detailed)
  and PDF attachments live right in the composer. Each response reserves
  space for future heatmaps, statistics, and evidence.
- **My Arsenal** — pitcher profile, pitch arsenal editor, and movement chart
- **Pitch Simulator** — pitch against a hitter from the mound: pick a pitch,
  aim, throw, and see a probability-driven result (see below)
- **Scouting Library** — report uploads and the example scouting report

## Features

- **PDF extraction** — three supported report formats, detected automatically:
  - *Pitcher process reports*: pitch types, velocity, usage, spin efficiency,
    IVB/HB, and report dates — apply directly to an editable My Arsenal profile
  - *Opponent statistical reports*: hitters, handedness, RHP/LHP splits, and
    all stat columns, with sample sizes (P) and missing values ("-") preserved
  - *Opponent heatmap reports*: hitter/handedness per page, with the original
    heatmaps displayed as rendered pages (values are never re-invented)
- **Extraction review** — the Scouting Library shows extracted hitters,
  statistics, source pages, and extraction errors; every table is editable so
  you can correct values before analysis
- **Scouting chat** — natural-language questions, per-report analysis depth in
  the composer, optional PDF attachments from the chat, demo-labeled responses
  with evidence/context expanders
- **Pitcher Profile** — throwing hand, editable pitch arsenal (type, velocity,
  usage, notes), and self-scouting notes (strengths / weaknesses / preferences)
- **Pitch Movement Chart** — interactive HB vs. IVB plot (catcher's view) with
  per-pitch movement inputs that update the chart live
- **Report Uploads** — separate upload cards for your own pitching report and
  opponent scouting reports, with filename/size/status feedback
- **Example Scouting Report** — fictional opposing lineup with per-hitter stat
  tables (TruMedia-style schema) and pitching recommendations

## Pitch Simulator (Phase 1)

An interactive at-bat from the pitcher's point of view. Choose a pitch
(four-seam, slider, changeup), click anywhere on the 5×5 target grid (inner
3×3 = strike zone, outer ring = chase area), and throw. The pitch flies with
its own movement, the hitter reacts, and the count updates until a strikeout,
walk, HBP, or ball in play. **Why?** shows the model's actual probabilities.

Keys: `1`–`3` pick a pitch, `Space` throws (or faces the hitter again).

**The hitters are synthetic demo profiles, not real MLB data**, and are
labeled that way in the UI.

How a pitch is simulated (`simulator/src/engine/`, pure TypeScript):

| Step | Module | What it does |
|------|--------|--------------|
| A | `execution.ts` | Target ≠ actual: location scatters around the aim point by the pitch's command (SD in feet) |
| B | `swing.ts` | P(swing) blends chase and zone-swing rates by depth in the zone, then pitch-type, platoon, and count adjustments |
| C | `contact.ts` | Given a swing: P(whiff), P(foul), P(in play) — always sums to 1 |
| D | `battedBall.ts` | Exit velocity, launch angle, spray angle → distance → a hit *probability*, then a sampled result |
| — | `atBat.ts` | Count state machine: fouls with two strikes, walks, strikeouts, HBP |

Randomness comes from a seedable RNG (`rng.ts`), so tests are reproducible;
open the dev server with `?seed=123` to replay a sequence. Hitter and pitcher
data load through `simulator/src/data/loaders.ts`, which validates profiles
and can accept data injected by the app (`window.PITCHIQ_DATA`) — the plug-in
point for scouting-report or API data in later phases.

The simulator is a Vite + React + TypeScript app compiled to one HTML file,
`pitchiq/static/simulator.html`, which is committed so the Streamlit app runs
without Node. To work on it (Node 20+):

```bash
cd simulator
npm install
npm run dev      # standalone at http://localhost:5173
npm test         # engine tests (Vitest)
npm run build    # rebuilds pitchiq/static/simulator.html
```

Roadmap: Phase 2 adds hitter heatmaps, richer command profiles, and batted-ball
visualization; Phase 3 connects real scouting reports, saves practice
sessions, and compares strategies.

## Quick Start

```bash
# 1. Install dependencies (Python 3.10+)
pip install -r requirements.txt

# 2. Launch the app
streamlit run app.py
```

Streamlit will open the app in your browser (default: http://localhost:8501).

## User Logins (Supabase)

PitchIQ requires sign-in (email + password) via [Supabase Auth](https://supabase.com/auth).

**Setup**

1. Create a project at [supabase.com](https://supabase.com).
2. In **Authentication → Providers**, make sure **Email** is enabled. For quick
   testing you can turn off **Confirm email**; leave it on for real use.
3. In **Authentication → URL Configuration**, set **Site URL** to your app's
   URL (`http://localhost:8501` locally, your deployed URL in production) so
   confirmation emails link back to the app.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill
   in `SUPABASE_URL` and `SUPABASE_ANON_KEY` (**Project Settings → API**).
   Use the public **anon** key only — never the `service_role` key.
5. **Create the profile table:** in Supabase open **SQL Editor → New query**,
   paste the contents of `supabase/schema.sql`, and click **Run**. This creates
   `pitcher_profiles` with row-level security so each user can only read and
   write their own profile. (Safe to re-run.)
6. `pip install -r requirements.txt` and `streamlit run app.py`.

**Deploying:** Streamlit needs a long-running server, so use
[Streamlit Community Cloud](https://streamlit.io/cloud) (free), Render, or
Railway rather than Vercel. Add the same two values in the host's secrets
settings.

**Behavior:** the whole app is gated behind login. On **My Arsenal → Save
profile**, the pitcher name, throwing hand, arsenal (including movement) and
self-scouting notes are saved to the user's account and restored at next
sign-in. Chat history and uploaded PDFs are *not* saved — they stay in session
memory, and signing out clears them. Sessions live in server memory, so a
browser refresh signs the user out (just sign back in; the saved profile
returns).

## Project Structure

```
app.py                        # Entry point: page config, login gate, navigation, footer
assets/
└── logo.svg                  # Sidebar logo
pitchiq/
├── auth.py                   # Supabase login: sign in/up/out, login screen, gate
├── profile_store.py          # Save/load each user's pitcher profile (Supabase)
├── config.py                 # Constants: pitch types, analysis modes, limits
├── state.py                  # Session-state initialization & helpers
├── styles.py                 # Minimal dark-theme CSS
├── data/
│   └── sample_data.py        # Fictional hitters + default arsenal (demo data)
├── extraction/
│   ├── extract.py            # Format detection, dispatch, page rendering
│   ├── pitcher_report.py     # Sockeye pitcher process reports
│   ├── opponent_stats.py     # TruMedia statistical grids (coordinate-based)
│   └── heatmap_report.py     # TruMedia heatmap pages (identify, don't invent)
├── services/
│   ├── pdf_service.py        # Upload validation + extraction entry point
│   └── report_service.py     # Report + answer assembly; future: RAG + LLM
├── static/
│   └── simulator.html        # Built Pitch Simulator (from simulator/)
└── ui/
    ├── scout.py              # Chat homepage (composer, messages, evidence)
    ├── pitcher_profile.py    # Arsenal editor, movement chart, report import
    ├── uploads.py            # Dual PDF upload cards + extraction status
    ├── extracted.py          # Extraction review/correction UI
    ├── scouting_report.py    # Hitter cards, stat tables, recommendations
    └── simulator.py          # Embeds the built Pitch Simulator
supabase/
└── schema.sql                # pitcher_profiles table + row-level security
simulator/                    # Pitch Simulator source (Vite + React + TS)
├── src/engine/               # Simulation engine + Vitest tests (no UI code)
├── src/data/                 # Sample pitcher/hitters (synthetic) + loaders
└── src/ui/                   # SVG scene, animation, HUD
tests/
└── test_extraction.py        # Extraction vs. original-PDF value tests
```

## Tests

```bash
python -m pytest tests/ -v
```

The tests compare extracted values against the original reference PDFs in
`journals/Scouting_Reports/` and skip automatically when those files are
absent.

## Data privacy

Scouting PDFs and extracted data stay local: `journals/Scouting_Reports/`,
`*.pdf`, and extracted output are gitignored and must never be committed.
Uploaded files are held in session memory only.

## Roadmap

| Version | Milestone |
|---------|-----------|
| V0.1 | ✅ Streamlit UI foundation |
| V0.2 | ✅ Dark theme, upload cards, interactive pitch-movement chart |
| V0.3 | ✅ Chat-style scouting workspace homepage + page navigation |
| V0.4 | ✅ Minimal ChatGPT-style redesign |
| **V0.5** | ✅ PDF extraction for pitcher, stats, and heatmap reports (this release) |
| V0.6 | RAG over extracted scouting data |
| V1.0 | LLM-generated personalized scouting reports |

### How future versions plug in

- `pitchiq/extraction/` is modular: each report format has its own parser and
  a detector rule in `extract.py`; new formats add a module + rule. The
  structured dict output is the contract RAG indexing will consume.
- `report_service.answer_scouting_question()` powers the Scout workspace and
  already receives the question, pitcher profile, uploaded-report metadata, and
  depth — its internals swap from sample data to RAG retrieval + an LLM call.
- `report_service.generate_scouting_report()` keeps its signature; its internals
  swap from sample data to RAG + LLM output.
- The UI renders whatever those services return, so no interface rewrite is needed.
