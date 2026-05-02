import requests

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

MAX_LENGTH = 4096


def send_update(text: str) -> bool:
    if len(text) <= MAX_LENGTH:
        return _post(text)

    # Split on newlines near the limit so we never cut mid-tag
    parts = []
    while text:
        if len(text) <= MAX_LENGTH:
            parts.append(text)
            break
        split_at = text.rfind("\n", 0, MAX_LENGTH)
        if split_at == -1:
            split_at = MAX_LENGTH
        parts.append(text[:split_at])
        text = text[split_at:].lstrip("\n")

    return all(_post(part) for part in parts)


def _post(text: str) -> bool:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=30)
        if resp.status_code != 200:
            print(f"Telegram error {resp.status_code}: {resp.text}")
            return False
        return True
    except Exception as e:
        print(f"Telegram send failed: {e}")
        return False
