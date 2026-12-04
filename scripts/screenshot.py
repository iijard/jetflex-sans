#!/usr/bin/env python3
"""Screenshot an HTML file: python scripts/screenshot.py specimen.html docs/specimen.png [width]"""
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

html = Path(sys.argv[1]).resolve()
out = sys.argv[2]
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1100
chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chrome")

with sync_playwright() as p:
    kwargs = {"args": ["--no-sandbox"]}
    if chrome:
        kwargs["executable_path"] = chrome
    browser = p.chromium.launch(**kwargs)
    page = browser.new_page(viewport={"width": width, "height": 800}, device_scale_factor=2)
    page.goto(f"file://{html}")
    page.wait_for_timeout(600)
    page.screenshot(path=out, full_page=True)
    browser.close()
