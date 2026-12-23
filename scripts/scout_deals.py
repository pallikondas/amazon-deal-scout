#!/usr/bin/env python3
"""Scout top 5 recent Amazon India deals from public RSS feeds — NO API key required.

Uses Google News RSS (en-IN locale, zero billing, zero API keys, zero external pip
dependencies) across Electronics & Gadgets, Home, Kitchen & Appliances, and Fashion
& Lifestyle, then writes sanitized deal data to data/deals.json for index.html.
"""

from __future__ import annotations

import html
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

IST = timezone(timedelta(hours=5, minutes=30))
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "deals.json"
USER_AGENT = "Mozilla/5.0 (compatible; AmazonIndiaDealScout/1.0)"

CATEGORY_FEEDS: list[tuple[str, str]] = [
    (
        "Electronics & Gadgets",
        '"Amazon" (headphones OR earbuds OR laptop OR smartphone OR smartwatch) (discount OR "price drop" OR "₹" OR "Rs") when:7d',
    ),
    (
        "Home, Kitchen & Appliances",
        '"Amazon" ("air fryer" OR "air conditioner" OR "AC" OR microwave OR kettle OR "washing machine" OR mixer) (deal OR discount OR sale) when:7d',
    ),
    (
        "Fashion & Lifestyle",
        '"Amazon" (shoes OR sneakers OR backpack OR wristwatch OR jacket OR luggage) (deal OR discount OR sale) when:7d',
    ),
]

PRICE_RE = re.compile(r"(?:₹|Rs\.?\s?|INR\s?)([0-9][0-9,]*(?:\.\d{1,2})?)", re.IGNORECASE)
DISCOUNT_RE = re.compile(r"(\d{1,2}\s*%\s*off|\bup to \d{1,2}%|\b\d{1,2}%\s*discount)", re.IGNORECASE)
NOISE_RE = re.compile(
    r"\b(stock|share price|layoffs?|lawsuit|union|warehouse|earnings|ceo|policy|alexa gets|travel deals|flights|prime video|movies?|rent or buy|shows?)\b",
    re.IGNORECASE,
)


def build_rss_url(query: str) -> str:
    params = urllib.parse.urlencode(
        {"q": query, "hl": "en-IN", "gl": "IN", "ceid": "IN:en"}
    )
    return f"https://news.google.com/rss/search?{params}"


def clean_text(raw: str) -> str:
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def strip_source_suffix(title: str, source: str) -> str:
    cleaned = clean_text(title)
    src = clean_text(source)
    if src and cleaned.endswith(f" - {src}"):
        cleaned = cleaned[: -(len(src) + 3)].strip()
    return cleaned


def extract_price(text: str) -> str:
    match = PRICE_RE.search(text)
    if not match:
        return "Check price on Amazon"
    raw_val = match.group(1)
    # Distinguish "gets Rs 26,500 discount" from actual selling price
    prefix = text[max(0, match.start() - 18) : match.start()].lower()
    suffix = text[match.end() : match.end() + 18].lower()
    if "discount" in suffix or "off" in suffix or "save" in prefix:
        return "Check price on Amazon"
    return f"₹{raw_val}"


def extract_discount(text: str) -> str:
    match = DISCOUNT_RE.search(text)
    if match:
        return clean_text(match.group(1))
    rs_off = re.search(
        r"(?:₹|Rs\.?\s?|INR\s?)([0-9][0-9,]*)\s*(?:off|discount|price cut|price drop)",
        text,
        re.IGNORECASE,
    )
    if rs_off:
        return f"₹{rs_off.group(1)} off"
    return ""


def score_item(title: str) -> int:
    score = 0
    if PRICE_RE.search(title):
        score += 3
    if DISCOUNT_RE.search(title) or re.search(r"\b(price drop|discount|deal|sale|off)\b", title, re.IGNORECASE):
        score += 2
    if re.search(r"\bamazon\b", title, re.IGNORECASE):
        score += 2
    return score


def build_amazon_search_query(title: str) -> str:
    q = re.sub(
        r"(?:gets|at|for|from)?\s*(?:₹|Rs\.?\s?|INR\s?)[0-9][0-9,]*(?:\.\d{1,2})?\s*(?:off|discount|price cut|price drop)?",
        " ",
        title,
        flags=re.IGNORECASE,
    )
    q = re.sub(
        r"\b(amazon|india|deal|deals|sale|discount|price drop|alert|details here|live now|best|goes on|gets)\b",
        " ",
        q,
        flags=re.IGNORECASE,
    )
    q = re.sub(r"[:|–—\-]+", " ", q)
    q = re.sub(r"\s+", " ", q).strip()
    return " ".join(q.split()[:6]) or title[:60]


def fetch_feed(category: str, query: str) -> list[dict[str, Any]]:
    url = build_rss_url(query)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()

    root = ET.fromstring(xml_data)
    items: list[dict[str, Any]] = []
    for node in root.findall(".//item"):
        source = node.findtext("source", "") or ""
        raw_title = node.findtext("title", "") or ""
        title = strip_source_suffix(raw_title, source)
        if not title or NOISE_RE.search(title) or re.search(r"\$\s?\d", title):
            continue
        link = (node.findtext("link", "") or "").strip()
        pub_date = (node.findtext("pubDate", "") or "").strip()
        search_q = build_amazon_search_query(title)
        buy_url = f"https://www.amazon.in/s?k={urllib.parse.quote_plus(search_q)}"

        items.append(
            {
                "_score": score_item(title),
                "title": title,
                "category": category,
                "price": extract_price(title),
                "original_price": "",
                "discount": extract_discount(title),
                "rating": "Verify",
                "rating_count": "Verify on Amazon",
                "seller_name": clean_text(source) or "News Feed",
                "seller_rating": "",
                "short_description": f"Spotted via {clean_text(source) or 'Google News India'}"
                + (f" ({pub_date[:16]})" if pub_date else "")
                + ". Click Search on Amazon.in to verify live price, 4.5★+ rating, and >90% seller score.",
                "thumbnail_url": "",
                "buy_url": buy_url,
                "_source_title": clean_text(source) or "Google News",
                "_source_url": link if link.startswith(("http://", "https://")) else "",
            }
        )
    items.sort(key=lambda x: x["_score"], reverse=True)
    return items


def collect_top_deals(limit: int = 5) -> dict[str, Any]:
    now_utc = datetime.now(timezone.utc)
    today_label = now_utc.strftime("%d %B %Y")

    buckets: list[list[dict[str, Any]]] = []
    for category, query in CATEGORY_FEEDS:
        try:
            buckets.append(fetch_feed(category, query))
        except Exception as exc:
            print(f"Warning: failed to fetch feed for {category}: {exc}")
            buckets.append([])

    # Round-robin across categories for balanced variety, deduplicating by normalized title
    selected: list[dict[str, Any]] = []
    seen: set[str] = set()
    sources: list[dict[str, str]] = []
    idx = 0
    while len(selected) < limit:
        added_any = False
        for bucket in buckets:
            if idx < len(bucket) and len(selected) < limit:
                item = bucket[idx]
                key = re.sub(r"[^a-z0-9]", "", item["title"].lower())[:50]
                if key not in seen:
                    seen.add(key)
                    if item["_source_url"]:
                        sources.append(
                            {
                                "title": f"{item['_source_title']} — {item['category']}",
                                "uri": item["_source_url"],
                            }
                        )
                    cleaned = {k: v for k, v in item.items() if not k.startswith("_")}
                    selected.append(cleaned)
                added_any = True
        if not added_any:
            break
        idx += 1

    return {
        "generated_at": now_utc.isoformat(),
        "model": "public-rss (no API key)",
        "summary": (
            f"Top {len(selected)} recent Amazon India deal highlights for {today_label}, "
            "sourced automatically from public Indian deal news RSS feeds with **zero API key or billing required**."
        ),
        "deals": selected,
        "disclaimer": (
            "Sourced from public RSS feeds (no Google Developer API). Live Amazon.in prices, "
            "4.5★+ ratings, thumbnails, and 90%+ seller feedback are not exposed in RSS—verify on Amazon.in before buying."
        ),
        "grounding_sources": sources[:6],
    }


def already_updated_today_ist(path: Path) -> bool:
    """Return True if data/deals.json already has deals generated today (IST)."""
    if not path.is_file():
        return False
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
        deals = existing.get("deals")
        generated_at = existing.get("generated_at")
        if not isinstance(deals, list) or len(deals) == 0 or not isinstance(generated_at, str):
            return False
        gen_dt = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
        return gen_dt.astimezone(IST).date() == datetime.now(IST).date()
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False


def main() -> int:
    force = "--force" in sys.argv[1:]
    if not force and already_updated_today_ist(OUTPUT_PATH):
        print(
            f"Skipping fetch: {OUTPUT_PATH} was already updated today (IST). "
            "Pass --force to refresh manually."
        )
        return 0

    result = collect_top_deals(limit=5)
    if not result["deals"]:
        raise RuntimeError("No deal items were retrieved from public RSS feeds.")
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['deals'])} deals to {OUTPUT_PATH} (no API key used)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
