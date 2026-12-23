# Amazon.in Deal Scout

A responsive HTML/Tailwind/JS chat app powered by **Google Gemini 2.5 Flash** with **Google Search grounding** to scout the top 5 daily Amazon India (`amazon.in`) deals rated **4.5★+** with **>90% seller ratings**.

## Automated Secrets Architecture (Recommended)

> **Never commit API keys to git.** Commit history is permanent—even deleting a key later leaves it exposed in history.

Instead, this repository uses **GitHub Actions Secrets** + a scheduled Python job:

1. **Secret storage:** Store `GEMINI_API_KEY` in **GitHub → Settings → Secrets and variables → Actions → New repository secret**.
2. **Scheduled fetch ([`.github/workflows/scout_deals.yml`](./.github/workflows/scout_deals.yml)):** Runs daily at **9:00 AM IST** (`03:30 UTC`) and on demand (`workflow_dispatch`). It injects `secrets.GEMINI_API_KEY` as an environment variable into [`scripts/scout_deals.py`](./scripts/scout_deals.py) (zero external pip dependencies).
3. **Secret-free output (`data/deals.json`):** The script writes only the sanitized top 5 deals and grounding source links to `data/deals.json` and commits the update.
4. **Zero-key browser UI (`index.html`):** When served over HTTP/HTTPS (e.g., GitHub Pages or `python3 -m http.server 8000`), `index.html` automatically loads `./data/deals.json` on startup—no API key needed in the browser. For ad-hoc live chat follow-ups, you can still optionally enter a key in the **Add API Key** drawer.
5. **90-day key rotation reminder ([`.github/workflows/key_rotation_reminder.yml`](./.github/workflows/key_rotation_reminder.yml)):** Opens a GitHub Issue on the 1st of Jan, Apr, Jul, and Oct with a checklist to rotate `GEMINI_API_KEY` and revoke the old key.

## Setup

### 1. Configure GitHub Secret
- Go to **Repo Settings → Secrets and variables → Actions**.
- Create a secret named **`GEMINI_API_KEY`** with a dedicated key from [Google AI Studio](https://aistudio.google.com/apikey) (restricted to the Generative Language API in Google Cloud Console).

### 2. Trigger the First Run
- Open the **Actions** tab → **Scout Daily Amazon.in Deals** → **Run workflow**.
- Once complete, `data/deals.json` will be populated with today's top 5 deals.

### 3. Run Locally (Optional)
```bash
cp .env.example .env
# Edit .env and paste your GEMINI_API_KEY (.env is gitignored)
python3 scripts/scout_deals.py
python3 -m http.server 8000
```
Then open `http://localhost:8000`.

## Notes & Limitations

- Google Search grounding does not always expose live seller feedback percentages or direct CDN image URLs for every Amazon India listing. When unavailable, the card displays an explicit fallback label rather than fabricating data.
- Prices, discounts, and stock fluctuate on Amazon.in—always verify on the product page before buying.
