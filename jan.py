import os
import re
import json
import requests
from playwright.sync_api import sync_playwright

TOKEN = os.environ["8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA"]
CHAT_ID = os.environ["8295417969"]

EXAM_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
STATE_FILE = "sent.json"

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(url, data={
        "chat_id": CHAT_ID,
        "text": message,
        "disable_web_page_preview": False
    }, timeout=30)
    r.raise_for_status()

def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"sent": []}

def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

def check_booking(browser):
    context = browser.new_context()
    page = context.new_page()

    try:
        page.goto(
            EXAM_URL,
            wait_until="domcontentloaded",
            timeout=60000
        )
        page.wait_for_timeout(5000)

        # یوازې د ثبت‌نام اړوند ښکاره لینکونه او تڼۍ
        items = page.locator(
            "a, button, [role='button']"
        )

        for i in range(items.count()):
            item = items.nth(i)

            try:
                if not item.is_visible() or not item.is_enabled():
                    continue

                label = (
                    item.inner_text()
                    or item.get_attribute("aria-label")
                    or item.get_attribute("title")
                    or ""
                ).strip()

                if not re.search(
                    r"\b(book|booking|register|registration)\b",
                    label,
                    re.I
                ):
                    continue

                print("Booking option found:", label)

                old_url = page.url
                old_pages = list(context.pages)

                try:
                    with page.expect_popup(timeout=12000) as popup:
                        item.click(timeout=15000)

                    destination = popup.value

                except Exception:
                    try:
                        item.click(timeout=15000)
                    except Exception as e:
                        print("Click failed:", e)
                        continue

                    try:
                        page.wait_for_url(
                            lambda url: url != old_url,
                            timeout=15000
                        )
                    except Exception:
                        pass

                    new_pages = [
                        p for p in context.pages
                        if p not in old_pages
                    ]

                    destination = (
                        new_pages[-1] if new_pages else page
                    )

                try:
                    destination.wait_for_load_state(
                        "domcontentloaded",
                        timeout=30000
                    )
                except Exception:
                    pass

                final_url = destination.url

                if (
                    final_url.startswith("https://")
                    and final_url != old_url
                ):
                    return final_url

            except Exception as e:
                print("Element error:", e)

        return None

    except Exception as e:
        print("Page error:", e)
        return None

    finally:
        context.close()

def main():
    state = load_state()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        try:
            print("Checking Goethe Kolkata A1...")

            booking_url = check_booking(browser)

            if not booking_url:
                print("No booking destination found.")
                return

            if booking_url in state["sent"]:
                print("Already notified:", booking_url)
                return

            send_telegram(
                "🚨 Goethe Kolkata A1 Booking Page Found!\n\n"
                "د Book تڼۍ وروسته خلاص شوی لینک:\n"
                + booking_url
                + "\n\nثبت‌نام خپله بشپړ کړه."
            )

            state["sent"].append(booking_url)
            save_state(state)

            print("Telegram notification sent!")

        finally:
            browser.close()

if __name__ == "__main__":
    main() 
