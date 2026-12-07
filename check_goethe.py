import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

TOKEN = os.getenv("8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA")
CHAT_ID = os.getenv("8295417969")

PAGE_URL = "https://www.goethe.de/ins/pk/en/spr/prf/anm.html"
SENT_FILE = "sent.json"

def telegram(text):
    requests.post(
        f"https://api.telegram.org/bot{TOKEN}/sendMessage",
        data={"chat_id": CHAT_ID, "text": text},
        timeout=30
    ).raise_for_status()

def load_sent():
    try:
        with open(SENT_FILE) as f:
            return set(json.load(f))
    except:
        return set()

def save_sent(data):
    with open(SENT_FILE, "w") as f:
        json.dump(list(data), f)

def run():
    sent = load_sent()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        telegram("د ګویته د ثبت‌نام لینک څارنه پیل شوه.")

        while True:
            try:
                page.goto(PAGE_URL, wait_until="domcontentloaded",
                          timeout=60000)
                page.wait_for_timeout(5000)

                buttons = page.locator("a").all()

                for button in buttons:
                    try:
                        label = (button.inner_text() or "").strip().lower()

                        if not any(x in label for x in
                                   ["book", "booking", "register"]):
                            continue

                        href = button.get_attribute("href")
                        if not href:
                            continue

                        full_link = page.evaluate(
                            "(href) => new URL(href, location.href).href",
                            href
                        )

                        context_text = awaitless = page.locator(
                            "body"
                        ).inner_text().lower()

                        if "islamabad" not in context_text:
                            continue

                        if not any(x in context_text for x in
                                   ["a1", "b1"]):
                            continue

                        if full_link in sent:
                            continue

                        # په نوې پاڼه کې د تڼۍ د خلاصولو هڅه
                        try:
                            with page.expect_popup(timeout=10000) as popup:
                                button.click()
                            form_page = popup.value
                        except:
                            button.click()
                            form_page = page

                        form_page.wait_for_load_state(
                            "domcontentloaded", timeout=30000
                        )
                        form_page.wait_for_timeout(3000)

                        direct_url = form_page.url
                        body = form_page.locator("body").inner_text().lower()

                        # د فورمې یا ثبت‌نام د پاڼې تایید
                        is_form = (
                            form_page.locator("form").count() > 0
                            or form_page.locator(
                                "input, select, textarea"
                            ).count() > 0
                        )

                        is_registration = any(x in body for x in [
                            "registration", "booking", "exam",
                            "candidate", "personal details"
                        ])

                        if is_form or is_registration:
                            telegram(
                                "🚨 د ثبت‌نام پاڼه پرانیستل شوه!\n\n"
                                f"🔗 مستقیم لینک:\n{direct_url}\n\n"
                                "📍 Islamabad\n"
                                "📘 د A1/B1 ثبت‌نام فورمه"
                            )

                            sent.add(full_link)
                            save_sent(sent)
                            browser.close()
                            return

                    except Exception as e:
                        print("د تڼۍ ستونزه:", e)

                print("تر اوسه د ثبت‌نام فورمه نه ده موندل شوې.")

            except Exception as e:
                print("د پاڼې ستونزه:", e)

            time.sleep(600)

if __name__ == "__main__":
    if not TOKEN or not CHAT_ID:
        raise ValueError("BOT_TOKEN او CHAT_ID تنظیم کړه")
    run() 
