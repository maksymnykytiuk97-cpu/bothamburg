import asyncio
import logging
import os
import re
from curl_cffi.requests import AsyncSession

logging.basicConfig(level=logging.INFO)

# Railway сам подставит эти значения из раздела Variables
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

seen_ids = set()

async def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": text, "parse_mode": "Markdown"}
    async with AsyncSession() as session:
        try:
            await session.post(url, json=payload, timeout=15)
        except Exception as e:
            logging.error(f"Ошибка ТГ: {e}")

async def check_saga():
    logging.info("Проверка SAGA...")
    url = "https://www.saga.hamburg/immobiliensuche?type=v&Kategorie=APARTMENT"
    
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'uk,ru-RU;q=0.9,ru;q=0.8,en-US;q=0.7,en;q=0.6',
        'referer': 'https://www.saga.hamburg/immobiliensuche?type=v',
        'sec-ch-ua': '"Chromium";v="148", "Google Chrome";v="148", "Not/A)Brand";v="99"',
        'sec-ch-ua-mobile': '?1',
        'sec-ch-ua-platform': '"iOS"',
        'user-agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
    }

    cookies = {
        'POWSESS': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1bmRlcl9hdHRhY2tfYWNjZXNzX2dyYW50ZWQiOnRydWUsImlhdCI6MTc3ODc2NTIxMiwiZXhwIjoxNzc4NzY4ODEyfQ.5VQSbuWRNEc0BYgTI2BJVmBwtEo8i17Aa0z7N1-B_s0',
        'PHPSESSID': 'b75606b02064b4dacc5651df757889d2'
    }

    async with AsyncSession() as session:
        try:
            response = await session.get(url, headers=headers, cookies=cookies, impersonate="safari_ios", timeout=20)
            if response.status_code == 200:
                found_ids = re.findall(r'data-id="(\d+)"', response.text)
                if not found_ids:
                    logging.info("Доступ есть. Квартир нет.")
                    return
                for f_id in found_ids:
                    if f_id not in seen_ids:
                        seen_ids.add(f_id)
                        link = f"https://www.saga.hamburg/immobiliensuche/details/{f_id}"
                        await send_telegram_message(f"🏠 **SAGA: Найдена квартира!**\nID: {f_id}\n[Открыть]({link})")
            else:
                logging.error(f"SAGA ошибка {response.status_code}")
        except Exception as e:
            logging.error(f"Ошибка запроса: {e}")

async def main():
    logging.info("Бот запущен на Railway.")
    await send_telegram_message("🚀 Бот запущен на Railway! Начинаю поиск квартир в Гамбурге.")
    while True:
        await check_saga()
        await asyncio.sleep(300)

if __name__ == "__main__":
    asyncio.run(main())