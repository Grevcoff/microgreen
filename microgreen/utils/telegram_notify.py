"""Отправка сообщений через Telegram Bot API (без внешних зависимостей)."""
from __future__ import annotations

import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Tuple


def send_telegram_message(bot_token: str, chat_id: str, text: str, timeout_sec: float = 20.0) -> Tuple[bool, str]:
    if not bot_token or not chat_id:
        return False, "Токен бота или chat_id не указаны."

    url = f"https://api.telegram.org/bot{urllib.parse.quote(bot_token)}/sendMessage"
    body = json.dumps({"chat_id": str(chat_id), "text": text}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec, context=ctx) as resp:
            payload = resp.read().decode("utf-8")
        data = json.loads(payload)
        if not data.get("ok"):
            return False, str(data.get("description") or payload)
        return True, ""
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        return False, f"HTTP {e.code}: {body}"
    except Exception as exc:
        return False, str(exc)
