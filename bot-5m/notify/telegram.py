"""Telegram notification module."""
import requests
from utils.config import CFG
from utils.logger import get_logger

log = get_logger()


def send(text: str):
    """
    Send alert message via Telegram.

    Args:
        text: Message text to send

    If Telegram credentials are not configured, logs the message instead.
    """
    token = CFG["bot_token"]
    chat = CFG["chat_id"]

    if not token or not chat:
        log.info(f"[ALERT] (no Telegram config) {text}")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    try:
        response = requests.post(url, json={"chat_id": chat, "text": text}, timeout=10)
        response.raise_for_status()
        log.debug(f"Telegram message sent successfully")
    except requests.exceptions.RequestException as e:
        log.error(f"Telegram error: {type(e).__name__}: {e}")
