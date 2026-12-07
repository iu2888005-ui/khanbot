import os
import re
import time
import hashlib
import requests
from playwright.sync_api import sync_playwright

URL = "https://www.goethe.de/ins/pk/en/spr/prf/gzsd1.cfm"
CITIES = ["Karachi", "Lahore", "Islamabad"]
KEYWORDS = ["book now", "book", "register", "anmeldung", "available", "registration open"]
STATE_FILE = ".last_alert_hash"

# ستاسو د تلګرام معلومات (که په GitHub Secrets کې نه وي، له دې ځایه یې اخلي)
BOT_TOKEN = os.environ.get("8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA ") or "8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA"
CHAT_ID = os.environ.get("8295417969 ") or "8295417969"


def send_telegram(message: str) -> None:
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        resp = requests.post(
            api_url,
            json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": False},
            timeout=20,
        )
        resp.raise_for_status()
        print("پیغام تلګرام ته ولیږل شو.")
    except Exception as e:
        print(f"تلګرام ته د لیږلو تېروتنه: {e}")


def load_last_hash() -> str:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    return ""


def save_last_hash(digest: str) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(digest)


def check_once(page) -> bool:
    page.goto(URL, wait_until="networkidle")
    page.wait_for_timeout(4000)

    body_text = page.inner_text("body")
    lines = [line.strip() for line in body_text.splitlines() if line.strip()]

    interactive_items = page.eval_on_selector_all(
        "a, button, input[type='submit'], [role='button']",
        """els => els.map(el => ({
            text: (el.innerText || el.value || el.getAttribute('aria-label') || '').trim(),
            href: el.href || ''
        }))""",
    )

    matched_cities = []
    matched_signals = []
    booking_links = []

    for city in CITIES:
        city_lines = [ln for ln in lines if re.search(rf"\b{re.escape(city)}\b", ln, re.I)]
        relevant_lines = [
            ln for ln in city_lines
            if "course" not in ln.lower() and "kurs" not in ln.lower()
        ]
        if relevant_lines:
            matched_cities.append(city)
            for ln in relevant_lines:
                low = ln.lower()
                if any(kw in low for kw in KEYWORDS):
                    matched_signals.append(f"{city}: {ln}")

    for item in interactive_items:
        t_low = item["text"].lower()
        h_low = item["href"].lower()
        if any(kw in t_low for kw in KEYWORDS) or "anmeldung" in h_low or "book" in h_low or "register" in h_low:
            if item["text"]:
                matched_signals.append(f"Button/Link: {item['text']}")
            if item["href"] and item["href"].startswith("http"):
                booking_links.append(item["href"])

    if not matched_signals and not booking_links:
        print("تر اوسه د A1 نوم لیکنې فعاله تڼۍ یا نښه ونه موندل شوه.")
        return False

    unique_signals = sorted(set(matched_signals))
    unique_links = sorted(set(booking_links))
    direct_link = unique_links[0] if unique_links else URL

    cities_str = ", ".join(sorted(set(matched_cities))) if matched_cities else "Karachi / Lahore / Islamabad (Check Page)"
    details_str = " | ".join(unique_signals[:5]) if unique_signals else "Booking indicator detected"

    fingerprint_source = f"{cities_str}||{details_str}||{direct_link}"
    current_hash = hashlib.sha256(fingerprint_source.encode("utf-8")).hexdigest()

    if current_hash == load_last_hash():
        print("دا خبرتیا مخکې لیږل شوې ده؛ بدلون نشته.")
        return True

    alert_message = (
        "🚨 GOETHE A1 EXAM BOOKING AVAILABLE!\n\n"
        "Exam: Goethe-Zertifikat A1\n"
        "Country: Pakistan\n"
        f"City: {cities_str}\n"
        f"Exam Date: Check Official Link ({details_str})\n"
        "Registration Status: OPEN\n"
        "Available Seats: Confirm on official page\n\n"
        "DIRECT BOOKING LINK:\n"
        f"{direct_link}\n\n"
        "ACTION REQUIRED:\n"
        "Open the booking link immediately and register for your A1 examination."
    )

    send_telegram(alert_message)
    save_last_hash(current_hash)
    return True


def main() -> None:
    # که لومړی ځل په لاسي ډول چالان شي، یو د ازموینې پیغام درته لیږي
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch":
        send_telegram("✅ د ګویته A1 څارونکی سیسټم په بریالیتوب فعال شو! اوس هره شېبه پاڼه څاري.")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        page.set_default_timeout(45000)

        # په هر ۱۵ دقیقو کې دننه ۶ ځله (هر ۲ دقیقې وروسته) پاڼه ګوري ترڅو دوامداره وي
        for attempt in range(6):
            try:
                print(f"کتنه شمېره {attempt + 1}...")
                found = check_once(page)
                if found:
                    break
            except Exception as e:
                print(f"تېروتنه (بیا هڅه به وشي): {e}")

            if attempt < 5:
                time.sleep(120)  # ۲ دقیقې انتظار

        browser.close()


if __name__ == "__main__":
    main() 
