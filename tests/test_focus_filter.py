#!/usr/bin/env python3
"""Unit tests for Amazon.in Deal Scout Focus tab filtering and data pipeline."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_HTML = ROOT / "index.html"
DEALS_JSON = ROOT / "data" / "deals.json"
SCRIPTS_DIR = ROOT / "scripts"

sys.path.insert(0, str(SCRIPTS_DIR))
import scout_deals  # noqa: E402

VALID_FOCUS_CATEGORIES = {
    "Electronics & Gadgets",
    "Home, Kitchen & Appliances",
    "Fashion & Lifestyle",
}


class FocusFilterMarkupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.html = INDEX_HTML.read_text(encoding="utf-8")

    def test_category_pills_present(self) -> None:
        pills = re.findall(r'data-category="([^"]+)"', self.html)
        self.assertEqual(
            pills,
            [
                "All",
                "Electronics & Gadgets",
                "Home, Kitchen & Appliances",
                "Fashion & Lifestyle",
            ],
        )

    def test_deal_cards_and_container_are_filterable(self) -> None:
        self.assertIn('data-deal-category="${category}"', self.html)
        self.assertIn('class="space-y-3 deals-list"', self.html)

    def test_filter_invoked_on_pill_click_and_render(self) -> None:
        self.assertGreaterEqual(self.html.count("applyCategoryFilter();"), 2)
        self.assertIn("aria-pressed", self.html)

    def test_matches_category_behavior_in_js(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")

        match = re.search(
            r"function matchesCategory\(dealCategory, selectedCategory\) \{[\s\S]*?\n      \}",
            self.html,
        )
        self.assertIsNotNone(match, "matchesCategory function not found in index.html")
        fn_source = match.group(0)

        js_test = f"""
const assert = require('node:assert/strict');
{fn_source}

const deals = [
  {{ title: 'Phone', category: 'Electronics & Gadgets' }},
  {{ title: 'Kettle', category: 'Home, Kitchen & Appliances' }},
  {{ title: 'Backpack', category: 'Fashion & Lifestyle' }},
  {{ title: 'Headphones', category: 'Electronics & Gadgets' }},
];

assert.equal(deals.filter(d => matchesCategory(d.category, 'All')).length, 4);
assert.equal(deals.filter(d => matchesCategory(d.category, 'Electronics & Gadgets')).length, 2);
assert.equal(deals.filter(d => matchesCategory(d.category, 'Home, Kitchen & Appliances')).length, 1);
assert.equal(deals.filter(d => matchesCategory(d.category, 'Fashion & Lifestyle')).length, 1);
assert.equal(matchesCategory('Electronics & Gadgets', 'Fashion & Lifestyle'), false);
assert.equal(matchesCategory('Kitchen Appliance', 'Home, Kitchen & Appliances'), true);
assert.equal(matchesCategory('Tech Accessory', 'Electronics & Gadgets'), true);
assert.equal(matchesCategory('', 'Fashion & Lifestyle'), false);
console.log('JS filter assertions passed');
"""
        proc = subprocess.run([node, "-e", js_test], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, f"JS test failed:\n{proc.stderr}\n{proc.stdout}")


class DealsDataAndScriptTests(unittest.TestCase):
    def test_deals_json_categories_match_focus_tabs(self) -> None:
        data = json.loads(DEALS_JSON.read_text(encoding="utf-8"))
        self.assertIsInstance(data.get("deals"), list)
        for deal in data["deals"]:
            self.assertIn(deal.get("category"), VALID_FOCUS_CATEGORIES)
            self.assertTrue(deal.get("buy_url", "").startswith("https://www.amazon.in/"))

    def test_already_updated_today_ist(self) -> None:
        ist = timezone(timedelta(hours=5, minutes=30))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "deals.json"
            now_ist = datetime.now(ist)
            path.write_text(
                json.dumps({"generated_at": now_ist.isoformat(), "deals": [{"title": "Deal"}]}),
                encoding="utf-8",
            )
            self.assertTrue(scout_deals.already_updated_today_ist(path))

            yesterday_ist = now_ist - timedelta(days=1)
            path.write_text(
                json.dumps({"generated_at": yesterday_ist.isoformat(), "deals": [{"title": "Deal"}]}),
                encoding="utf-8",
            )
            self.assertFalse(scout_deals.already_updated_today_ist(path))

    def test_price_and_discount_extractors(self) -> None:
        self.assertEqual(scout_deals.extract_price("Phone on sale at ₹14,499"), "₹14,499")
        self.assertEqual(
            scout_deals.extract_price("Galaxy S26 Plus gets Rs 26,500 discount"),
            "Check price on Amazon",
        )
        self.assertEqual(
            scout_deals.extract_discount("Galaxy S26 Plus gets Rs 26,500 discount"),
            "₹26,500 off",
        )
        self.assertEqual(
            scout_deals.extract_discount("Shoes up to 80% off today"),
            "up to 80%",
        )


if __name__ == "__main__":
    unittest.main()
