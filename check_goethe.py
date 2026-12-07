import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import subprocess
import time
import json
import os

TOKEN = "8688494134:AAEFObEX1p4syZwUBPVe-iG5GXkWDj311CA "
CHAT_ID = "8295417969"

URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"

STATE_FILE = "sent.json"

def telegram(message):
    api = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    r = requests.post(api, data={
        "chat_id": CHAT_ID,
        "text": message
    }, timeout=30)
    r.raise_for_status()

def open_chrome(url):
    subprocess.run([
        "am", "start",
        "-a", "android.intent.action.VIEW",
        "-d", url
    ])

def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except:
        return {"sent": []}

def check_goethe():
    state = load_state()

    try:
        r = requests.get(
            URL,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )
        r.raise_for_status()

        soup = BeautifulSoup(r.text, "html.parser")

        for a in soup.find_all("a", href=True):
            label = a.get_text(" ", strip=True).lower()

            if any(word in label for word in
                   ["book", "booking", "register", "registration"]):

                link = urljoin(URL, a["href"])

                if link in state["sent"]:
                    continue

                if not link.startswith("https://"):
                    continue

                telegram(
                    "🚨 Goethe Kolkata A1 Booking link:\n" + link
                )

                state["sent"].append(link)

                with open(STATE_FILE, "w") as f:
                    json.dump(state, f)

                open_chrome(link)
                print("Link sent and opened:", link)

    except Exception as e:
        print("Error:", e)

telegram("Goethe Kolkata A1 Checker Started!")

while True:
    check_goethe()
    time.sleep(600) 
