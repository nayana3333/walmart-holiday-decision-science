"""Static DOM and data contract check for the generated offline dashboard.

Complements tests/e2e (real browser): this one runs anywhere with no browser installed.
"""
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
html = (ROOT / "dashboard" / "Walmart_Dashboard.html").read_text(encoding="utf-8")

EXPECTED_PAGES = ["exec", "holiday", "types", "econ", "forecast", "stores", "pilot"]
EXPECTED_CHARTS = 8
EXPECTED_TABLES = 9


class ContractParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tabs, self.pages, self.canvases, self.tables, self.scripts = [], [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "button" and a.get("role") == "tab":
            self.tabs.append(a["data-page"])
        if tag == "section" and a.get("id", "").startswith("page-"):
            self.pages.append(a["id"][5:])
        if tag == "canvas" and a.get("id"):
            self.canvases.append(a["id"])
        if tag == "table" and a.get("id"):
            self.tables.append(a["id"])


parser = ContractParser()
parser.feed(html)
assert parser.tabs == EXPECTED_PAGES, parser.tabs
assert parser.pages == EXPECTED_PAGES, parser.pages
assert len(parser.canvases) == EXPECTED_CHARTS, parser.canvases
assert len(parser.tables) == EXPECTED_TABLES, parser.tables

match = re.search(r'<script id="dashboard-data" type="application/json">(.*?)</script>', html, re.S)
assert match, "embedded dashboard data block is missing"
data = json.loads(match.group(1))

# Every dataset the page reads must exist and be non-empty.
used = set(re.findall(r"DATA\.(\w+)", html))
assert used, "page does not reference any dataset"
for key in sorted(used):
    assert data.get(key), f"Empty or missing dashboard dataset: {key}"

# Every DOM target must be wired to code that populates it.
script_body = html.split('<script id="dashboard-data"', 1)[1]
for ident in parser.canvases + parser.tables:
    assert script_body.count(f"'{ident}'") >= 1, f"DOM target is never populated: {ident}"

# No unreplaced template tokens, external requests, or literal bad values.
assert not re.search(r"__[A-Z0-9_]{6,}__", html), "unreplaced build placeholder"
assert not re.search(r"""(?:src|href)=["']https?://(?!github\.com/nayana3333)""", html), "unexpected external resource"
assert "fonts.googleapis.com" not in html
assert not re.search(r">\s*(?:undefined|NaN)\s*<", html, re.I)
assert not any(isinstance(v, float) and v != v for rows in data.values() for r in rows for v in r.values())

print(f"dashboard_contract_ok tabs={len(parser.tabs)} canvases={len(parser.canvases)} tables={len(parser.tables)}")
