import customtkinter as ctk
from tkinter import messagebox

from database import Database
from utils.advisor_digest import build_microgreen_digest
from utils.notifications_scheduler import send_digest_now


class NotificationsTelegramWindow(ctk.CTkFrame):
    """Настройка Telegram‑дайджеста и предпросмотр."""

    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        self.pack(fill="both", expand=True)

        title = ctk.CTkLabel(self, text="Telegram · рекомендации потока", font=ctk.CTkFont(size=24, weight="bold"))
        title.pack(pady=(20, 8))

        info = (
            "Создайте бота через @BotFather и скопируйте токен.\n"
            "chat_id — ваш id или id группы, куда бот может писать (иногда нужно сначала написать боту /start)."
        )
        ctk.CTkLabel(self, text=info, wraplength=740, justify="left").pack(padx=24, anchor="w")

        form = ctk.CTkFrame(self)
        form.pack(fill="x", padx=24, pady=14)

        chk_row = ctk.CTkFrame(form, fg_color="transparent")
        chk_row.pack(fill="x", pady=(0, 8))

        self.enabled_var = ctk.BooleanVar(value=(self.db.get_setting("TELEGRAM_ENABLED") or "0") == "1")
        self.enabled_switch = ctk.CTkSwitch(
            chk_row,
            text="Авто‑отправка дайджеста в Telegram по расписанию",
            variable=self.enabled_var,
            command=self._persist_enabled_flag,
        )
        self.enabled_switch.pack(anchor="w")

        rows = [
            ("TELEGRAM_BOT_TOKEN", "Токен бота"),
            ("TELEGRAM_CHAT_ID", "chat_id"),
            ("NOTIFY_INTERVAL_MIN", "Интервал, мин."),
            ("FLOW_TARGET_SLOTS", "Цель активных лотков на каждый сорт"),
            ("TELEGRAM_DEDUPE", "Дедупликация текстов при авто‑отправке (1 или 0)"),
        ]

        self.entries = {}
        grid = ctk.CTkFrame(form, fg_color="transparent")
        grid.pack(fill="x")
        masked_keys = {"TELEGRAM_BOT_TOKEN"}

        for idx, (key, label) in enumerate(rows):
            ctk.CTkLabel(grid, text=f"{label}:", anchor="w", width=360).grid(
                row=idx, column=0, sticky="w", pady=3
            )
            raw = self.db.get_setting(key) or ""
            ent = ctk.CTkEntry(grid, width=320, show="*" if key in masked_keys else "")
            ent.insert(0, str(raw))
            ent.grid(row=idx, column=1, sticky="we", padx=6, pady=3)
            ent.bind("<FocusOut>", lambda e, k=key, w=ent: self._save_entry(k, w))
            ent.bind("<Return>", lambda e, k=key, w=ent: self._save_entry(k, w))
            self.entries[key] = ent

        grid.columnconfigure(1, weight=1)

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(pady=12)

        ctk.CTkButton(btns, text="Сохранить настройки", command=self.save_all_settings, width=200).pack(
            side="left", padx=6
        )
        ctk.CTkButton(btns, text="Обновить предпросмотр", command=self.refresh_preview, width=200).pack(
            side="left", padx=6
        )
        ctk.CTkButton(btns, text="Отправить сейчас (тест)", command=self.send_test, width=220).pack(
            side="left", padx=6
        )

        ctk.CTkLabel(self, text="Текущий текст дайджеста:", anchor="w").pack(padx=24, anchor="w")
        self.preview = ctk.CTkTextbox(self, height=340)
        self.preview.pack(fill="both", expand=True, padx=24, pady=(4, 20))

        self.refresh_preview()

    def _persist_enabled_flag(self):
        self.db.set_setting("TELEGRAM_ENABLED", "1" if self.enabled_var.get() else "0")

    def _save_entry(self, key: str, widget: ctk.CTkEntry):
        self.db.set_setting(key, widget.get().strip())

    def save_all_settings(self):
        for key, widget in self.entries.items():
            self.db.set_setting(key, widget.get().strip())
        self._persist_enabled_flag()
        messagebox.showinfo("Сохранено", "Настройки записаны в базу приложения.")

    def refresh_preview(self):
        msg = build_microgreen_digest(self.db)
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", msg)

    def send_test(self):
        self.save_all_settings()
        ok, err = send_digest_now(self.db)
        if ok:
            messagebox.showinfo("Отправлено", "Запрос к Telegram отправлен успешно.")
        else:
            messagebox.showerror("Ошибка", err or "Не удалось отправить сообщение.")
