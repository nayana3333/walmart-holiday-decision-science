"""Real-browser tests for the generated dashboard (Playwright).

Skipped automatically when Playwright or a Chromium-based browser is unavailable, so the default
``pytest`` run stays dependency-free. CI installs ``requirements-dev.txt`` and runs them.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = ROOT / "dashboard" / "Walmart_Dashboard.html"
PAGES = ["exec", "holiday", "types", "econ", "forecast", "stores", "pilot"]
# canvas id -> page that owns it
CHARTS = {
    "chartTrend": "exec", "chartActionMix": "exec", "chartHolidayLift": "holiday", "chartConfidence": "holiday",
    "chartTypes": "types", "chartEcon": "econ", "chartForecast": "forecast", "chartPower": "pilot",
}
# table id -> (page, expected body rows)
TABLES = {
    "tblHoliday": ("holiday", 45), "tblStats": ("holiday", 46), "tblEcon": ("econ", 46),
    "tblForecast": ("forecast", 2), "tblScopes": ("forecast", 46), "tblStores": ("stores", 45),
    "tblPower": ("pilot", 6), "tblTrends": ("pilot", 5), "tblControls": ("pilot", 44),
}


def _launch(playwright):
    args = ["--no-sandbox"]
    candidates = [{"channel": "chrome"}, {}]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        path = os.environ.get("CHROME_PATH") or shutil.which(name)
        if path:
            candidates.append({"executable_path": path})
    for kwargs in candidates:
        try:
            return playwright.chromium.launch(args=args, **kwargs)
        except Exception:  # noqa: BLE001 - try the next candidate
            continue
    message = "no Chromium-based browser available for Playwright"
    if os.environ.get("REQUIRE_E2E"):  # CI sets this so a missing browser fails loudly instead of skipping
        pytest.fail(message)
    pytest.skip(message)


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as playwright:
        instance = _launch(playwright)
        yield instance
        instance.close()


@pytest.fixture()
def page(browser):
    context = browser.new_context(viewport={"width": 1366, "height": 900}, reduced_motion="reduce")
    page = context.new_page()
    page.problems = []
    page.on("pageerror", lambda e: page.problems.append(f"pageerror: {e}"))
    page.on("console", lambda m: page.problems.append(f"console.{m.type}: {m.text}") if m.type in ("error", "warning") else None)
    page.on("requestfailed", lambda r: page.problems.append(f"requestfailed: {r.url}"))
    # The dashboard must be fully offline: only file:, data: and blob: URLs are acceptable.
    page.external = []
    page.on("request", lambda r: page.external.append(r.url) if not r.url.startswith(("file:", "data:", "blob:")) else None)
    page.goto(DASHBOARD.as_uri())
    page.wait_for_selector("#tickerStrip .cell")
    yield page
    context.close()


def open_tab(page, name):
    page.click(f'nav.tabs [data-page="{name}"]')
    page.wait_for_function("(n) => !document.getElementById('page-' + n).hidden", arg=name)
    page.wait_for_timeout(250)


def painted_pixels(page, canvas_id):
    return page.evaluate(
        """(id) => {
            const c = document.getElementById(id), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
            let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n;
        }""", canvas_id)


def test_loads_offline_without_errors(page):
    for name in PAGES:
        open_tab(page, name)
    assert page.problems == []
    assert page.external == []


def test_every_page_renders_charts_at_full_width_and_tables_with_rows(page):
    for name in PAGES:
        open_tab(page, name)
        for canvas, owner in CHARTS.items():
            if owner != name:
                continue
            box = page.eval_on_selector(f"#{canvas}", "e => ({w: e.clientWidth, h: e.clientHeight})")
            container = page.eval_on_selector(f"#{canvas}", "e => e.parentElement.clientWidth")
            # Regression guard: charts created while their tab was hidden used to stay ~440px wide.
            assert box["w"] >= container - 2 and box["h"] > 200, (canvas, box, container)
            assert painted_pixels(page, canvas) > 2000, canvas
        for table, (owner, rows) in TABLES.items():
            if owner == name:
                assert page.locator(f"#{table} tbody tr").count() == rows, table
        body = page.inner_text(f"#page-{name}")
        assert "undefined" not in body and "NaN" not in body and "[object" not in body, name


def test_ticker_and_findings_match_the_data(page):
    ticker = page.inner_text("#tickerStrip")
    assert "7.84%" in ticker and "0 / 45" in ticker and "143" in ticker
    findings = page.inner_text("#findings")
    assert "Pilot Store 7" in findings and "1.87% MAPE" in findings


def test_deep_link_and_keyboard_navigation(browser):
    context = browser.new_context(viewport={"width": 1366, "height": 900})
    page = context.new_page()
    page.goto(DASHBOARD.as_uri() + "#pilot")
    page.wait_for_selector("#page-pilot:not([hidden])")
    assert page.get_attribute("#tab-pilot", "aria-selected") == "true"
    page.focus("#tab-pilot")
    page.keyboard.press("ArrowRight")  # wraps to the first tab
    page.wait_for_selector("#page-exec:not([hidden])")
    assert page.url.endswith("#exec")
    page.keyboard.press("End")
    page.wait_for_selector("#page-pilot:not([hidden])")
    context.close()


def test_tables_sort_when_headers_are_clicked(page):
    open_tab(page, "stores")
    first = lambda: page.inner_text("#tblStores tbody tr:first-child td:first-child")  # noqa: E731
    assert first() == "Store 7"  # default: highest holiday lift
    page.click('#tblStores th button[data-key="store_id"]')
    assert first() == "Store 1"
    page.click('#tblStores th button[data-key="store_id"]')
    assert first() == "Store 45"
    assert page.get_attribute('#tblStores th:first-child', "aria-sort") == "descending"


def test_store_filters_search_and_export(page):
    open_tab(page, "stores")
    page.click('#storeFilters [data-f="EXPAND HOLIDAY MARKDOWNS"]')
    assert page.locator("#tblStores tbody tr").count() == 10
    assert "Showing 10 of 45" in page.inner_text("#storeCount")
    page.click('#storeFilters [data-f="ALL"]')
    page.fill("#storeSearch", "7")
    assert page.locator("#tblStores tbody tr").count() == 4  # stores 7, 17, 27, 37
    page.fill("#storeSearch", "999")
    assert "No rows match" in page.inner_text("#tblStores tbody")
    page.fill("#storeSearch", "")
    with page.expect_download() as download:
        page.click("#storeExport")
    assert download.value.suggested_filename == "walmart_store_recommendations.csv"


def test_forecast_scope_selector_and_row_click(page):
    open_tab(page, "forecast")
    assert "Aggregate" in page.inner_text("#forecastTitle")
    page.select_option("#forecastScope", "Store 7")
    assert "Store 7" in page.inner_text("#forecastTitle")
    assert "10.03%" in page.inner_text("#tblForecast")
    page.click('#tblScopes tbody tr[data-key="Store 12"]')
    assert page.input_value("#forecastScope") == "Store 12"


def test_economic_term_selector_updates_chart_and_table(page):
    open_tab(page, "econ")
    before = page.inner_text("#tblEcon tbody tr:first-child")
    page.select_option("#econTerm", "fuel_price")
    assert "Fuel price" in page.inner_text("#econTitle")
    assert page.inner_text("#tblEcon tbody tr:first-child") != before
    assert painted_pixels(page, "chartEcon") > 2000


@pytest.mark.parametrize("name", PAGES)
def test_no_horizontal_overflow_on_a_phone(browser, name):
    context = browser.new_context(viewport={"width": 390, "height": 844})
    page = context.new_page()
    page.goto(DASHBOARD.as_uri() + f"#{name}")
    page.wait_for_selector(f"#page-{name}:not([hidden])")
    page.wait_for_timeout(300)
    assert page.evaluate("document.documentElement.scrollWidth") <= 390
    context.close()
