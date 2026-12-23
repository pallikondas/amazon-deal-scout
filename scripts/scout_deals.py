#!/usr/bin/env python3
"""Scout today's top 5 Amazon India deals via Gemini 2.5 Flash + Google Search grounding.

Reads GEMINI_API_KEY from the environment (provided by GitHub Actions Secrets in CI
or a local shell/.env export — never hardcoded or committed to git) and writes
sanitized deal data (no secrets) to data/deals.json for index.html to load.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

MODEL_NAME = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
API_ENDPOINT = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL_NAME}:generateContent"
)
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "deals.json"
DEFAULT_CATEGORIES = (
    "Electronics & Gadgets, Home, Kitchen & Appliances, and Fashion & Lifestyle"
)


def load_dotenv_if_present() -> None:
    """Minimal .env loader (no external dependencies) for local development."""
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def sanitize_url(url: Any) -> str:
    if not isinstance(url, str):
        return ""
    candidate = url.strip()
    try:
        parsed = urlparse(candidate)
        return candidate if parsed.scheme in {"http", "https"} and parsed.netloc else ""
    except ValueError:
        return ""


def build_system_instruction(today_label: str) -> str:
    return "\n".join(
        [
            f"You are an Amazon India (amazon.in) Deal Scout assistant. Today's date is {today_label}.",
            "Use Google Search grounding to find real, current deals available on amazon.in.",
            f"Focus categories: {DEFAULT_CATEGORIES}.",
            "Strict quality criteria: product rating 4.5 stars or higher, and seller rating above 90% positive",
            "(only state a seller percentage if found in search results — never fabricate seller percentages, ratings counts, prices, or image URLs).",
            "Respond ONLY with a fenced JSON block (```json ... ```) matching this schema:",
            "{",
            '  "summary": "1-2 sentence overview of today\'s picks.",',
            '  "deals": [',
            "    {",
            '      "title": "Exact product name",',
            '      "category": "Electronics & Gadgets | Home, Kitchen & Appliances | Fashion & Lifestyle",',
            '      "price": "₹X,XXX",',
            '      "original_price": "₹X,XXX or empty string",',
            '      "discount": "XX% off or empty string",',
            '      "rating": "4.6",',
            '      "rating_count": "e.g. 12,450 or null if unavailable",',
            '      "seller_name": "Seller name or empty string",',
            '      "seller_rating": "e.g. 94% positive OR null if not verified in search",',
            '      "short_description": "Concise 2-line highlight of why it is a great deal.",',
            '      "thumbnail_url": "Direct https image URL if found in search results, otherwise empty string",',
            '      "buy_url": "Direct https://www.amazon.in/... product link if found in search results, otherwise empty string"',
            "    }",
            "  ],",
            '  "disclaimer": "Brief note about live price/stock/seller verification on Amazon.in."',
            "}",
            "Return up to 5 deals. Never invent URLs, fake thumbnails, or fake seller ratings.",
        ]
    )


def extract_deals_json(raw_text: str) -> dict[str, Any]:
    candidates: list[str] = []
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", raw_text, re.IGNORECASE)
    if fenced:
        candidates.append(fenced.group(1).strip())
    candidates.append(raw_text.strip())

    for candidate in candidates:
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict) and isinstance(parsed.get("deals"), list):
                return parsed
        except json.JSONDecodeError:
            start = candidate.find("{")
            end = candidate.rfind("}")
            if start != -1 and end > start:
                try:
                    parsed = json.loads(candidate[start : end + 1])
                    if isinstance(parsed, dict) and isinstance(parsed.get("deals"), list):
                        return parsed
                except json.JSONDecodeError:
                    continue

    raise ValueError("Model response did not contain a valid JSON object with a 'deals' array.")


def normalize_deal(item: dict[str, Any]) -> dict[str, Any]:
    return {
        "title": str(item.get("title") or "Amazon India Product").strip(),
        "category": str(item.get("category") or "Top Deal").strip(),
        "price": str(item.get("price") or "Check price on Amazon").strip(),
        "original_price": str(item.get("original_price") or "").strip(),
        "discount": str(item.get("discount") or "").strip(),
        "rating": str(item.get("rating") or "4.5+").strip(),
        "rating_count": item.get("rating_count"),
        "seller_name": str(item.get("seller_name") or "").strip(),
        "seller_rating": str(item.get("seller_rating") or "").strip(),
        "short_description": str(item.get("short_description") or "").strip(),
        "thumbnail_url": sanitize_url(item.get("thumbnail_url")),
        "buy_url": sanitize_url(item.get("buy_url")),
    }


def extract_grounding_sources(candidate: dict[str, Any]) -> list[dict[str, str]]:
    chunks = (
        candidate.get("groundingMetadata", {}).get("groundingChunks", [])
        if isinstance(candidate, dict)
        else []
    )
    sources: list[dict[str, str]] = []
    for chunk in chunks[:8]:
        web = chunk.get("web") if isinstance(chunk, dict) else None
        if not isinstance(web, dict):
            continue
        uri = sanitize_url(web.get("uri"))
        if not uri:
            continue
        sources.append({"title": str(web.get("title") or urlparse(uri).netloc), "uri": uri})
    return sources


def fetch_deals(api_key: str) -> dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    today_label = now_utc.strftime("%d %B %Y")
    prompt = (
        f"Scout the top 5 Amazon India deals for today ({today_label}) across "
        f"{DEFAULT_CATEGORIES}. Only include products rated 4.5 stars or above with "
        "seller rating above 90% when verified. Provide thumbnails, ratings count, "
        "seller rating, short description, and buy links."
    )

    payload = {
        "system_instruction": {"parts": [{"text": build_system_instruction(today_label)}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.4},
    }

    url = f"{API_ENDPOINT}?key={api_key}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {body}") from exc

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini API returned no candidates.")

    candidate = candidates[0]
    parts = candidate.get("content", {}).get("parts", [])
    raw_text = "\n".join(str(p.get("text", "")) for p in parts if isinstance(p, dict)).strip()
    if not raw_text:
        raise RuntimeError("Gemini API returned an empty text response.")

    parsed = extract_deals_json(raw_text)
    deals = [normalize_deal(d) for d in parsed.get("deals", [])[:5] if isinstance(d, dict)]
    if not deals:
        raise RuntimeError("Parsed response contained zero deals.")

    return {
        "generated_at": now_utc.isoformat(),
        "model": MODEL_NAME,
        "summary": str(parsed.get("summary") or f"Top {len(deals)} Amazon India deals for {today_label}.").strip(),
        "deals": deals,
        "disclaimer": str(
            parsed.get("disclaimer")
            or "Prices, discounts, stock, and seller feedback percentages can change quickly on Amazon.in—please verify on the product page before purchasing."
        ).strip(),
        "grounding_sources": extract_grounding_sources(candidate),
    }


def main() -> int:
    load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print(
            "ERROR: GEMINI_API_KEY is not set. Set it in GitHub Actions Secrets "
            "or in a local .env file (never commit it to git).",
            file=sys.stderr,
        )
        return 1

    result = fetch_deals(api_key)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['deals'])} deals to {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
