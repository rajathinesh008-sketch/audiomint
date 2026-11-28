"""Capture the remaining AudioMind report screens without overwriting the
existing screenshot set produced by ``capture_screenshots.py``.

Prerequisites are the same: the demo database is seeded, the backend is
running on ``http://127.0.0.1:8000``, and Playwright plus a local Chrome or
Edge build are available.  The script writes three additional PNG files:

    screenshot_register.png
    screenshot_recording.png
    screenshot_report_recording.png
"""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "report_src" / "images"
CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def _browser_path() -> str:
    for candidate in CHROME_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    raise SystemExit("Chrome or Edge was not found. Install a Chromium browser first.")


def _dismiss_toast(page) -> None:
    button = page.locator(".toast .icon-button")
    if button.count():
        button.first.click()
        page.wait_for_timeout(250)


def _shot(page, name: str) -> None:
    _dismiss_toast(page)
    path = OUTPUT / name
    page.screenshot(path=str(path), full_page=False)
    print(f"wrote {path.relative_to(ROOT)}")


def _prepare(page) -> None:
    page.add_style_tag(content="html, body, * { scroll-behavior: auto !important; }")
    page.wait_for_timeout(150)


def _scroll_to_card(page, title: str) -> None:
    heading = page.get_by_role("heading", name=title, exact=False).first
    heading.evaluate(
        "el => el.closest('section').scrollIntoView({block: 'start', behavior: 'instant'})"
    )
    page.wait_for_timeout(700)


def main(base_url: str) -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=_browser_path(),
            headless=True,
            args=[
                "--force-device-scale-factor=1",
                "--no-sandbox",
                "--disable-gpu",
                "--disable-dev-shm-usage",
            ],
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        page.goto(base_url, wait_until="networkidle")
        page.wait_for_selector(".auth-panel")
        _prepare(page)

        page.get_by_role("button", name="Register", exact=True).click()
        page.wait_for_timeout(500)
        _shot(page, "screenshot_register.png")

        page.get_by_role("button", name="Sign in", exact=True).click()
        page.locator('input[placeholder="demo"]').fill("demo")
        page.locator('input[type="password"]').first.fill("Demo1234")
        page.locator("form.auth-form button[type=submit]").click()
        page.wait_for_selector(".workspace-page", timeout=20_000)
        page.wait_for_timeout(1200)
        _prepare(page)

        page.get_by_role("button", name="Record", exact=True).click()
        page.wait_for_timeout(600)
        _shot(page, "screenshot_recording.png")

        page.locator(".nav-item", has_text="History").click()
        page.wait_for_selector(".history-page")
        page.wait_for_timeout(600)
        item = page.locator(".history-item", has_text="siren").first
        item.get_by_role("button", name="Open report").click()
        page.wait_for_selector(".report-page", timeout=20_000)
        page.wait_for_timeout(1400)
        _prepare(page)
        _scroll_to_card(page, "Recording")
        _shot(page, "screenshot_report_recording.png")

        browser.close()
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture additional AudioMind report screens.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    raise SystemExit(main(args.base_url))
