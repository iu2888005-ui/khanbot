import os
import asyncio
import requests
from playwright.async_api import async_playwright

BOT_TOKEN = os.environ["8711596639:AAG-DlcuHqsfkCTTzzNumBqjtTBPWMEbQ1Y "]
CHAT_ID = os.environ["8295417969"]

START_URL = "https://www.goethe.de/ins/in/en/spr/prf/gzsd1.cfm"


def send_telegram(message, url=None):
    api = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

    data = {
        "chat_id": CHAT_ID,
        "text": message
    }

    if url:
        data["reply_markup"] = {
            "inline_keyboard": [[
                {"text": "CONTINUE", "url": url}
            ]]
        }

    response = requests.post(api, json=data, timeout=30)
    response.raise_for_status()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()

        page = await context.new_page()

        print("Opening Goethe A1 page...")

        await page.goto(
            START_URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(5000)

        # د Book یا Register تڼۍ لټول
        patterns = [
            "book",
            "register",
            "registration",
            "booking"
        ]

        target = None

        for pattern in patterns:
            locator = page.get_by_role(
                "link",
                name=__import__("re").compile(pattern, __import__("re").I)
            )

            if await locator.count() > 0:
                target = locator.first
                break

            locator = page.get_by_role(
                "button",
                name=__import__("re").compile(pattern, __import__("re").I)
            )

            if await locator.count() > 0:
                target = locator.first
                break

        if target is None:
            send_telegram(
                "Goethe A1 پاڼه خلاصه شوه، خو د Book/Register تڼۍ پیدا نه شوه. اوس مهال د امتحان د نېټو یا بکینګ لینک موجودیت نه دی تایید شوی.",
                START_URL
            )
            print("Booking button not found.")
            await browser.close()
            return

        print("Booking button found. Clicking...")

        try:
            async with page.expect_popup(timeout=15000) as popup_info:
                await target.click()

            booking_page = await popup_info.value

        except Exception:
            await target.click()
            booking_page = page

        await booking_page.wait_for_load_state(
            "domcontentloaded",
            timeout=30000
        )

        await booking_page.wait_for_timeout(4000)

        final_url = booking_page.url

        if final_url != START_URL:
            send_telegram(
                "د Goethe د Book تڼۍ کېکاږل شوه. دا د هغې وروسته پرانیستل شوی لینک دی:",
                final_url
            )
            print("Final booking URL:", final_url)
        else:
            send_telegram(
                "Book تڼۍ کېکاږل شوه، خو نوې پاڼه یا نوی لینک ونه موندل شو.",
                START_URL
            )

        await browser.close()


if __name__ == "__main__":
    asyncio.run(main()) 
