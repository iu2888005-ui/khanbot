import os
import re
import json
import time
import requests
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

# Telegram credentials
TOKEN = os.environ["8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA"]
CHAT_ID = os.environ["8295417969"]

# Goethe India - Kolkata A1 Exam
EXAMS = {
    "Kolkata A1": "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"
}

STATE_FILE = "sent.json"

KEYWORDS = re.compile(
    r"\b(book|booking|register|registration|"
    r"book now|register now|exam registration)\b",
    re.I
)

def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    response = requests.post(
        url,
        data={
            "chat_id": CHAT_ID,
            "text": message,
            "disable_web_page_preview": False
        },
        timeout=30
    )
    response.raise_for_status()


def load_state():
    try:
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return {"sent": []}


def save_state(state):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)


def find_booking(browser, level, exam_url):

    context = browser.new_context()
    page = context.new_page()

    try:
        page.goto(
            exam_url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        page.wait_for_timeout(5000)

        # ټول ښکاره لینکونه او تڼۍ پیدا کول
        candidates = page.locator(
            "a, button, [role='button']"
        ).all()

        for button in candidates:

            try:
                if not button.is_visible():
                    continue

                if not button.is_enabled():
                    continue

                label = (
                    button.inner_text()
                    or button.get_attribute("aria-label")
                    or button.get_attribute("title")
                    or ""
                ).strip()

                href = button.get_attribute("href") or ""

                if not KEYWORDS.search(label):
                    continue

                print("Booking button found:", label)

                old_pages = list(context.pages)
                old_url = page.url

                # د نوي ټب یا نوې پاڼې انتظار
                try:
                    with page.expect_popup(timeout=10000) as popup:
                        button.click(timeout=15000)

                    destination = popup.value

                except Exception:
                    # که په هماغه ټب کې پاڼه بدله شي
                    try:
                        button.click(timeout=10000)
                    except Exception:
                        pass

                    page.wait_for_timeout(5000)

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
                        timeout=20000
                    )
                except Exception:
                    pass

                destination.wait_for_timeout(3000)

                final_url = destination.url

                if final_url in (old_url, exam_url):
                    continue

                parsed = urlparse(final_url)

                if parsed.scheme not in ("http", "https"):
                    continue

                print("Final booking URL:", final_url)

                return final_url

            except Exception as error:
                print("Button error:", error)

        return None

    except Exception as error:
        print("Page error:", error)
        return None

    finally:
        context.close()


def main():

    state = load_state()

    send_telegram(
        "🤖 Goethe Kolkata A1 Checker فعال شو!\n"
        "د امتحان د Booking تڼۍ پلټنه پیل شوه."
    )

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        for level, exam_url in EXAMS.items():

            print("Checking:", level)

            booking_url = find_booking(
                browser,
                level,
                exam_url
            )

            if not booking_url:
                print("Booking link not found.")
                continue

            if booking_url in state["sent"]:
                print("Already notified:", booking_url)
                continue

            send_telegram(
                "🚨 Goethe Kolkata A1 Booking Link Found!\n\n"
                "🌍 Country: India\n"
                "📍 Centre: Kolkata\n"
                "📘 Exam: A1\n\n"
                "👇 د Book تڼۍ وروسته ترلاسه شوی لینک:\n"
                f"{booking_url}\n\n"
                "د ثبت‌نام معلومات خپله بشپړ کړه."
            )

            state["sent"].append(booking_url)
            save_state(state)

        browser.close()


if __name__ == "__main__":
    main() 
