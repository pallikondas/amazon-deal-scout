# Amazon.in Deal Scout

A responsive HTML/Tailwind/JS deal dashboard & optional chat app that automatically collects daily Amazon India (`amazon.in`) deal highlights using **public RSS feeds — no Google Developer API, no API key, and no billing account required**.

## How It Works (Zero API Key)

1. **Public RSS collector ([`scripts/scout_deals.py`](./scripts/scout_deals.py)):** Zero-dependency Python script that queries Google News India RSS feeds (`hl=en-IN&gl=IN&ceid=IN:en`) across:
   - *Electronics & Gadgets*
   - *Home, Kitchen & Appliances*
   - *Fashion & Lifestyle*
   It filters out non-product noise and US-dollar headlines, extracts INR prices/discounts when mentioned, and builds direct `amazon.in` search links.
2. **Daily GitHub Actions workflow ([`.github/workflows/scout_deals.yml`](./.github/workflows/scout_deals.yml)):** Runs daily at **9:00 AM IST** (`03:30 UTC`) and on demand (`workflow_dispatch`) with **no secrets required**, committing the refreshed [`data/deals.json`](./data/deals.json).
3. **Zero-key frontend ([`index.html`](./index.html)):** Automatically loads `./data/deals.json` on startup when served over HTTP/HTTPS (e.g., GitHub Pages or `python3 -m http.server 8000`).
4. **Optional live Gemini chat:** The **Add API Key** drawer in `index.html` remains available if you ever want to paste a key manually for ad-hoc chat follow-ups.

## Run Locally

```bash
python3 scripts/scout_deals.py
python3 -m http.server 8000
```
Then open `http://localhost:8000`.

## Limitations

- Public RSS feeds do not expose live Amazon.in product ratings (`4.5★+`), ratings counts, thumbnails, or seller feedback percentages (`>90%`). Each card clearly marks unverified fields and links straight to Amazon.in search so you can confirm before buying.
- Prices and discounts fluctuate quickly on Amazon.in.
