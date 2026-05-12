"""Периодический дайджест рекомендаций в Telegram."""
from __future__ import annotations

import hashlib
from tkinter import BaseWidget

from database import Database
from utils.advisor_digest import build_microgreen_digest
from utils.telegram_notify import send_telegram_message


class NotificationsScheduler:
    def __init__(self, root: BaseWidget, db: Database):
        self.root = root
        self.db = db
        self._job = None

    def start(self):
        """Запускает цикл после небольшой задержки (чтобы успели отрисоваться виджеты)."""
        self._schedule_tick(2500)

    def _schedule_tick(self, delay_ms: int):
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except Exception:
                pass
        self._job = self.root.after(delay_ms, self._tick)

    def _tick(self):
        self._job = None
        try:
            enabled = (self.db.get_setting("TELEGRAM_ENABLED") or "0") == "1"
            interval_min_raw = self.db.get_setting("NOTIFY_INTERVAL_MIN") or "60"
            try:
                interval_min = max(15, int(interval_min_raw))
            except ValueError:
                interval_min = 60

            if enabled:
                token = (self.db.get_setting("TELEGRAM_BOT_TOKEN") or "").strip()
                chat = (self.db.get_setting("TELEGRAM_CHAT_ID") or "").strip()
                text = build_microgreen_digest(self.db, include_timestamp=True)
                digest_for_hash = build_microgreen_digest(self.db, include_timestamp=False)
                h = hashlib.sha256(digest_for_hash.encode("utf-8", errors="ignore")).hexdigest()
                last = self.db.get_setting("TELEGRAM_LAST_DIGEST_HASH") or ""
                dedupe = (self.db.get_setting("TELEGRAM_DEDUPE") or "1") == "1"
                if text.strip() and token and chat:
                    if not dedupe or h != last:
                        ok, err = send_telegram_message(token, chat, text)
                        if not ok and err:
                            print("[Telegram]", err)
                        if ok:
                            self.db.set_setting("TELEGRAM_LAST_DIGEST_HASH", h)
                elif text.strip() and (not token or not chat):
                    print("[Telegram] включён, но не задан token/chat_id — отправка пропущена.")

            delay_ms = interval_min * 60 * 1000
            self._schedule_tick(delay_ms)
        except Exception as exc:
            print("[notifications]", exc)
            self._schedule_tick(600_000)


def send_digest_now(db: Database) -> tuple[bool, str]:
    token = (db.get_setting("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (db.get_setting("TELEGRAM_CHAT_ID") or "").strip()
    text = build_microgreen_digest(db, include_timestamp=True)
    if not text.strip():
        return False, "Пустое сообщение."
    if not token or not chat:
        return False, "Не заданы TELEGRAM_BOT_TOKEN и/или TELEGRAM_CHAT_ID."
    ok, err = send_telegram_message(token, chat, text)
    return ok, err or "Ок."
