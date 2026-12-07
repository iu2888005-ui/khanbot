import os
import re
import requests
from playwright.sync_api import sync_playwright

URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm?examId=5E5DCF8E82DAFFD7DCDD02C32A9D0B0E7AD48D7BBF91AFE10AFC0EF8D092C9FCD8C9BBC5D9147D47D4E8FD830ED64E80EFF38F9757D104C8F12CD21398D2CEED"

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN") or "8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA"
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID") or "8295417969"


def send_telegram(text: str) -> None:
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={"chat_id": CHAT_ID, "text": text, "disable_web_page_preview": False},
        timeout=25,
    ).raise_for_status()


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()
        page.set_default_timeout(45000)

        page.goto(URL, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)

        # که د کوکیز تڼۍ وي، بنده یې کړي
        for name in ["Accept", "Agree", "OK", "Allow all", "Zustimmen"]:
            cookie_btn = page.get_by_role("button", name=re.compile(name, re.I))
            if cookie_btn.count() > 0 and cookie_btn.first.is_visible():
                try:
                    cookie_btn.first.click(timeout=3000)
                    page.wait_for_timeout(1500)
                    break
                except Exception:
                    pass

        # د BOOK تڼۍ پیدا کول
        book_btn = page.locator("a, button, input[type='submit'], [role='button']").filter(
            has_text=re.compile(r"^\s*book(\s+now)?\s*$", re.I)
        ).first

        if book_btn.count() == 0:
            book_btn = page.locator("a, button, input[type='submit'], [role='button']").filter(
                has_text=re.compile(r"\b(book|register|anmeldung)\b", re.I)
            ).first

        if book_btn.count() == 0:
            print("BOOK تڼۍ ونه موندل شوه.")
            browser.close()
            return

        before_url = page.url
        book_btn.scroll_into_view_if_needed(timeout=5000)

        opened_url = ""

        # لومړی ګورو که نوی ټب/پنجره خلاصوي
        try:
            with context.expect_page(timeout=8000) as popup_info:
                book_btn.click(timeout=7000)
            popup = popup_info.value
            popup.wait_for_load_state("domcontentloaded", timeout=20000)
            popup.wait_for_timeout(2000)
            opened_url = popup.url
            popup.close()
        except Exception:
            # که په همدې پاڼه کې نوی لینک ته ځي
            try:
                page.wait_for_timeout(4000)
                page.wait_for_load_state("domcontentloaded", timeout=15000)
            except Exception:
                pass
            if page.url != before_url:
                opened_url = page.url

        # که بیا هم لینک نه و بدل شوی، د href attribute وګوره
        if not opened_url:
            href = (book_btn.get_attribute("href") or "").strip()
            if href.startswith("http"):
                opened_url = href

        browser.close()

        if opened_url:
            send_telegram(f"🔗 خلاص شوی لینک:\n{opened_url}")
            print("لینک تلګرام ته ولېږل شو:", opened_url)
        else:
            print("تڼۍ کلیک شوه خو نوی لینک ترلاسه نه شو.")


if __name__ == "__main__":
    main() 
