import sys
import requests
from playwright.sync_api import sync_playwright

def fetch(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--disable-setuid-sandbox"])
        page = browser.new_page()
        page.goto(url, timeout=120000)
        page.wait_for_load_state("networkidle")
        html = page.content()
        browser.close()

        return html

if __name__ == "__main__":
    fetch(sys.argv[1])
