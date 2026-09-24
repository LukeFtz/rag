import sys
import requests
from playwright.sync_api import sync_playwright

def fetch(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu", "--disable-setuid-sandbox"])
        page = browser.new_page()
        page.goto(url, timeout=120000)
        page.wait_for_load_state("networkidle")
        content_url = next(
            (f.url for f in page.frames if f.url != url and f.url.startswith("http") and "youtube" not in f.url),
            None
        )
        html = page.content()
        browser.close()

    if content_url:
        resp = requests.get(content_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=120)
        print(resp.text)
    else:
        print(html)

if __name__ == "__main__":
    fetch(sys.argv[1])
