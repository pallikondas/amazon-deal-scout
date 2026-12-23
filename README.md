# Amazon.in Deal Scout

A responsive HTML/Tailwind/JS deal dashboard & optional chat app that automatically collects daily Amazon India (`amazon.in`) deal highlights using **public RSS feeds — no Google Developer API, no API key, and no billing account required**.

Live site: **https://pallikondas.github.io/amazon-deal-scout/**

## How It Works (Zero API Key)

1. **Public RSS collector ([`scripts/scout_deals.py`](./scripts/scout_deals.py)):** Zero-dependency Python script that queries Google News India RSS feeds (`hl=en-IN&gl=IN&ceid=IN:en`) across:
   - *Electronics & Gadgets*
   - *Home, Kitchen & Appliances*
   - *Fashion & Lifestyle*
   It filters out non-product noise and US-dollar headlines, extracts INR prices/discounts when mentioned, builds direct `amazon.in` search links, and skips re-fetching if `data/deals.json` was already updated today in IST (pass `--force` to refresh manually).
2. **Daily GitHub Actions workflow ([`.github/workflows/scout_deals.yml`](./.github/workflows/scout_deals.yml)):** Runs daily at **9:00 AM IST** (`03:30 UTC`) and on demand (`workflow_dispatch`) with **no secrets required**, runs the unit tests, and commits the refreshed [`data/deals.json`](./data/deals.json).
3. **Zero-key frontend ([`index.html`](./index.html)):** Automatically loads `./data/deals.json` on startup, caches the day's snapshot in `localStorage` (IST date key), and supports interactive Focus category filtering across all 3 categories.
4. **Automated unit tests ([`tests/test_focus_filter.py`](./tests/test_focus_filter.py) & [`.github/workflows/tests.yml`](./.github/workflows/tests.yml)):** Runs on every push/PR to `main` and before daily deal commits.
5. **Optional live Gemini chat:** The **Add API Key** drawer in `index.html` remains available if you ever want to paste a key manually for ad-hoc chat follow-ups.

## AI SDLC — BMAD Method

This repository includes the official **BMAD Method (`7.3.0`)** installed for **Antigravity** under [`.agents/skills/`](./.agents/skills/) (with `bmad-core-tools` and `bmad-method` modules).

- **Available roles & workflows:** Analyst, PM, PO, Architect, UX Designer, Dev, Build/Build-Auto, Code Review, Shard Pro, Project Context, Retrospective, Party Mode, and more.
- **First-time setup:** Start your coding agent in this repo and say **`bmad setup`** to finish the 2 setup questions.
- **Check status / update later:**
  ```bash
  npx bmad-method status --tools antigravity
  npx bmad-method update
  ```

## Run Locally

```bash
python3 scripts/scout_deals.py
python3 -m unittest discover -s tests -v
python3 -m http.server 8000
```
Then open `http://localhost:8000`.

## Limitations

- Public RSS feeds do not expose live Amazon.in product ratings (`4.5★+`), ratings counts, thumbnails, or seller feedback percentages (`>90%`). Each card clearly marks unverified fields and links straight to Amazon.in search so you can confirm before buying.
- Prices and discounts fluctuate quickly on Amazon.in.
