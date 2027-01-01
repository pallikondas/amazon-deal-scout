<!-- Verified 2026-12-23 against a32a23c. -->

# amazon-deal-scout

Daily Amazon India (`amazon.in`) deal highlights dashboard with an optional browser-side Gemini chat UI. Static HTML/Tailwind/JS (`index.html`), Python 3.12 stdlib RSS collector (`scripts/scout_deals.py`), hosted on GitHub Pages (`https://pallikondas.github.io/amazon-deal-scout/`). Planning output lives in `_bmad-output/`.

## Policy

### Branching & PR rules
- PRs only for code, UI, config, test, and workflow changes — branch off `main`, open a PR, and require `.github/workflows/tests.yml` to pass before merging. Do not push directly to `main` (sole exception: automated `github-actions[bot]` commits to `data/deals.json` from `.github/workflows/scout_deals.yml`).
- Keep PRs focused; when a PR changes `index.html`, verify mobile/desktop layout and tokens against `design/DESIGN.md`.

### Frozen & managed files
- Never hand-edit `data/deals.json` — generated exclusively by `scripts/scout_deals.py`.
- Never hand-edit `.agents/skills/**` or `skills-lock.json` — managed by `npx bmad-method install|update`; put overrides in `_bmad/custom/` instead.
- Never hand-edit `_bmad/scripts/**` — refreshed exclusively by `bmad setup`.
- Never commit `.env` or `.env.*` (except `.env.example`).

### Security & dependencies
- Public repository (`pallikondas/amazon-deal-scout`): keep real API keys only in GitHub Actions Secrets or a user's browser `localStorage`; never embed a Gemini API key in `index.html` or `data/deals.json`.
- Keep `scripts/scout_deals.py` and `tests/` zero-dependency (Python 3.12 stdlib; Node.js 22 built-ins for JS assertions).
- Escape all untrusted external strings and restrict URLs to `http:` / `https:` when rendering in `index.html`.
- Keep the daily workflow keyless (public RSS mode) until Cloud Billing is attached to `gen-lang-client-0378129365`.

## Where things are

- Editing UI layout, colors, fonts, badges, or components: follow `design/DESIGN.md` and `design/tokens.css`.
- Configuring local environment variables (optional Gemini key): see `.env.example`.
- Updating human-facing setup docs or onboarding overview (Tier 3): see `README.md`.
- Deal collection & IST same-day skip guard: `scripts/scout_deals.py` → outputs `data/deals.json`.
- Automated daily run & CI test gate: `.github/workflows/scout_deals.yml` (daily at `03:30 UTC` / 09:00 IST) and `.github/workflows/tests.yml`.
- Unit tests (Focus filter markup, JS `matchesCategory`, data schema, script helpers): `tests/test_focus_filter.py`.
- BMAD setup, config & customizations: `_bmad/config.toml` and `_bmad/custom/` (single-repo `monorepo`; design system at `design/`).

## Running and verifying

- Run `python3 -m unittest discover -s tests -v` before opening a PR (requires Python 3.12 and Node.js 22 for the JS filter check, matching `.github/workflows/tests.yml`).
- Run `python3 scripts/scout_deals.py` to refresh `data/deals.json`; pass `--force` to bypass the IST same-day skip guard when testing a mid-day refresh.
- Push/merge to `main` automatically triggers `.github/workflows/tests.yml` and GitHub Pages deployment from `main` (`/`).

## Conventions that differ from defaults

- Category names across `index.html` Focus pills, `scripts/scout_deals.py`, and `data/deals.json` must match exactly: `Electronics & Gadgets`, `Home, Kitchen & Appliances`, `Fashion & Lifestyle`.
- Amazon search URLs (`/s?k=...`) display CTA label `Search on Amazon.in` and keep the cleaned query URL; only direct product URLs display `Buy on Amazon.in`.
- `localStorage` daily snapshot cache (`amazon_deal_scout_daily_cache`) is keyed by IST (`UTC+05:30`) `YYYY-MM-DD`, not UTC or browser local timezone.

## Known pitfalls

- Do not switch the Gemini model back to `gemini-2.5-flash` — new API keys return HTTP 404; use `gemini-3.5-flash-lite`.
- Do not enable `google_search` grounding on a Free Tier Gemini API key — returns `429 RESOURCE_EXHAUSTED` until Cloud Billing is attached.
- Do not drop `data-deal-category="${category}"`, `.deals-list`, `aria-pressed`, or `applyCategoryFilter()` in `index.html` — Focus tabs must filter rendered cards immediately, not just live Gemini prompts.
- Include an inline SVG favicon in `index.html` — missing `/favicon.ico` causes console 404s.
