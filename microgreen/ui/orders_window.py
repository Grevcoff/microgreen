"""Заказы: позиции, подбор партий, PDF накладной, закрытие продажи."""

from __future__ import annotations

import os
from typing import Callable, Optional

import customtkinter as ctk
from tkinter import messagebox

from database import Database
from utils.invoice_pdf import export_order_waybill_pdf


class OrdersWindow(ctk.CTkFrame):
    """Список заказов и быстрый переход к карточке."""

    def __init__(self, master, db: Database):
        super().__init__(master)
        self.db = db
        self.pack(fill="both", expand=True)

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=16, pady=12)

        ctk.CTkLabel(hdr, text="Заказы и накладные", font=ctk.CTkFont(size=24, weight="bold")).pack(
            side="left"
        )
        ctk.CTkButton(hdr, text="+ Новый заказ", command=self._new_order, width=170).pack(side="right", padx=4)
        ctk.CTkButton(hdr, text="Обновить список", command=self.reload, width=160).pack(side="right")

        self.list_scroll = ctk.CTkScrollableFrame(self, height=480)
        self.list_scroll.pack(fill="both", expand=True, padx=16, pady=(4, 12))

        self.reload()

    def reload(self):
        for w in self.list_scroll.winfo_children():
            w.destroy()

        orders = self.db.get_orders()
        if not orders:
            ctk.CTkLabel(self.list_scroll, text="Заказов пока нет.").pack(anchor="w", pady=6)
            return

        status_ru = {
            "draft": "черновик",
            "picking": "подбор",
            "completed": "закрыт",
            "cancelled": "отменён",
        }
        for o in orders:
            row = ctk.CTkFrame(self.list_scroll)
            row.pack(fill="x", pady=4)
            st = status_ru.get(o["status"], o["status"])
            title = (
                f"Заказ #{o['id']} · {o.get('buyer_name') or '—'} · {st} · {o.get('created_at') or ''}"
            )
            ctk.CTkLabel(row, text=title, anchor="w").pack(side="left", padx=6)

            oid = int(o["id"])
            ctk.CTkButton(
                row,
                text="Открыть",
                width=110,
                command=lambda x=oid: OrderEditorDialog(self, self.db, x, self.reload),
            ).pack(side="right", padx=6)

    def _new_order(self):
        dlg = CreateOrderDialog(self, self.db, self.reload)
        dlg.after(250, dlg.lift)


class CreateOrderDialog(ctk.CTkToplevel):
    def __init__(self, parent, db: Database, reload_callback):
        super().__init__(parent)
        self.db = db
        self.reload_callback = reload_callback
        self.title("Новый заказ")

        frm = ctk.CTkFrame(self)
        frm.pack(padx=14, pady=14)

        buyers = db.get_all_buyers()
        if not buyers:
            messagebox.showerror("Ошибка", "Сначала добавьте покупателя в разделе «Покупатели».")
            self.destroy()
            return

        ctk.CTkLabel(frm, text="Покупатель:").grid(row=0, column=0, sticky="w")
        combo = ctk.CTkComboBox(frm, values=[b["name"] for b in buyers], width=320)
        combo.set(buyers[0]["name"])
        combo.grid(row=0, column=1, padx=8)

        ctk.CTkLabel(frm, text="Примечания:").grid(row=1, column=0, sticky="nw", pady=(8, 0))
        notes = ctk.CTkTextbox(frm, width=320, height=90)
        notes.grid(row=1, column=1, padx=8, pady=(8, 0))

        def save():
            name = combo.get().strip()
            b = next((x for x in buyers if x["name"] == name), None)
            if not b:
                messagebox.showerror("Ошибка", "Покупатель не найден.")
                return
            txt = notes.get("1.0", "end").strip()
            oid = self.db.create_order(b["id"], txt or None)
            self.destroy()
            self.reload_callback()
            OrderEditorDialog(parent, self.db, oid, self.reload_callback)

        ctk.CTkButton(frm, text="Создать", command=save, width=160).grid(row=2, column=1, sticky="e", pady=12)
        self.grab_set()


class PickLotDialog(ctk.CTkToplevel):
    def __init__(self, parent, db: Database, order_id: int, order_line_id: int, refresh_cb: Callable[[], None]):
        super().__init__(parent)
        self.db = db
        self.order_id = order_id
        self.order_line_id = order_line_id
        self.refresh_cb = refresh_cb

        line = next((x for x in db.get_order_lines(order_id) if x["id"] == order_line_id), None)
        if not line:
            messagebox.showerror("Ошибка", "Строка заказа не найдена.")
            self.destroy()
            return

        self.title(f"Подбор лота · {line.get('variety_name')}")

        frm = ctk.CTkFrame(self)
        frm.pack(fill="both", expand=True, padx=14, pady=14)

        assigned = db.get_line_assignments(order_line_id)
        remaining = max(0, line["qty"] - len(assigned))

        ctk.CTkLabel(frm, text=f"Осталось закрепить: {remaining}", anchor="w").pack(fill="x")

        dp = float(line.get("default_sale_price") or 0)
        ctk.CTkLabel(frm, text="Цена продажи (₽):").pack(anchor="w", pady=(8, 0))
        price_e = ctk.CTkEntry(frm)
        price_e.pack(fill="x")
        if dp > 0:
            price_e.insert(0, str(dp))

        lots = db.get_pickable_lots_for_variety(line["variety_id"])
        # Лот уже закреплён за этим же заказом не показывается в запросе, но нужно включить возможность ошибки qty

        if not lots:
            ctk.CTkLabel(frm, text="Нет свободных лотов нужного сорта (ready/harvested).").pack(pady=10)

        vals = []
        for l in lots:
            vals.append(f"{l['lot_code']} · {l['status']} · {l['variety_name']}")

        combo = ctk.CTkComboBox(frm, values=vals if vals else ["—"], width=520)
        if vals:
            combo.set(vals[0])
        combo.pack(fill="x", pady=(6, 0))

        err = []

        def save():
            if remaining <= 0:
                messagebox.showinfo("", "Строка уже укомплектована.")
                self.destroy()
                return
            if not vals:
                return
            sel = combo.get()
            lot_code = sel.split(" · ", 1)[0].strip()
            lot = next((x for x in lots if x["lot_code"] == lot_code), None)
            if not lot:
                messagebox.showerror("Ошибка", "Выберите лот из списка.")
                return
            try:
                price = float(price_e.get().replace(",", "."))
                if price <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректная цена.")
                return

            ok = self.db.attach_lot_to_order_line(order_line_id, int(lot["id"]), price)
            if not ok:
                messagebox.showerror("Ошибка", "Не удалось закрепить лот (занят или не тот статус).")
                return
            self.refresh_cb()
            self.destroy()

        ctk.CTkButton(frm, text="Закрепить", command=save, width=180).pack(pady=12, anchor="e")
        self.grab_set()


class OrderEditorDialog(ctk.CTkToplevel):
    def __init__(self, parent, db: Database, order_id: int, reload_callback: Optional[Callable[[], None]] = None):
        super().__init__(parent)
        self.db = db
        self.order_id = order_id
        self.reload_callback = reload_callback

        meta = db.get_order(order_id) or {}
        self.title(f"Заказ #{order_id}")
        self.geometry("900x780")

        self.body = ctk.CTkFrame(self)
        self.body.pack(fill="both", expand=True, padx=12, pady=12)

        blocked = meta.get("status") in ("completed", "cancelled")

        frm = ctk.CTkFrame(self.body)
        frm.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(frm, text="Покупатель:", width=140, anchor="w").grid(row=0, column=0, sticky="w")
        buyers = self.db.get_all_buyers()
        names = [b["name"] for b in buyers]

        buyer_menu = ctk.CTkComboBox(
            frm,
            values=names or ["—"],
            width=360,
            state="disabled" if blocked else "normal",
        )
        init_name = ""
        bid = meta.get("buyer_id")
        if bid is not None:
            br = self.db.get_buyer(int(bid))
            if br:
                init_name = br["name"]
        if not init_name:
            init_name = meta.get("buyer_name") or ""
        if not init_name and names:
            init_name = names[0]
        buyer_menu.set(init_name or (names[0] if names else ""))
        buyer_menu.grid(row=0, column=1, sticky="we", padx=8)

        ctk.CTkLabel(frm, text="Примечания:", anchor="w").grid(row=1, column=0, sticky="nw", pady=(10, 0))
        notes_txt = ctk.CTkTextbox(frm, width=640, height=80)
        if meta.get("notes"):
            notes_txt.insert("1.0", str(meta["notes"]))
        notes_txt.configure(state=("disabled" if blocked else "normal"))
        notes_txt.grid(row=1, column=1, sticky="we", pady=(10, 0), padx=8)

        frm.columnconfigure(1, weight=1)

        def save_header():
            if blocked:
                return
            name = buyer_menu.get().strip()
            b = next((x for x in buyers if x["name"] == name), None)
            if not b:
                messagebox.showerror("Ошибка", "Покупатель не найден.")
                return
            txt = notes_txt.get("1.0", "end").strip()
            cursor = self.db.conn.cursor()
            cursor.execute("UPDATE orders SET buyer_id = ?, notes = ? WHERE id = ?", (b["id"], txt, order_id))
            self.db.conn.commit()
            messagebox.showinfo("Сохранено", "Шапка заказа обновлена.")

        if not blocked:
            ctk.CTkButton(frm, text="Сохранить шапку", command=save_header).grid(
                row=2, column=1, sticky="e", padx=8, pady=(10, 0)
            )

        self._lines_holder = ctk.CTkFrame(self.body)
        self._lines_holder.pack(fill="both", expand=True)

        act = ctk.CTkFrame(self, fg_color="transparent")
        act.pack(fill="x", padx=12, pady=(0, 10))

        if not blocked:
            ctk.CTkButton(act, text="Экспорт PDF накладной", command=self._pdf, width=200).pack(side="left", padx=4)
            ctk.CTkButton(
                act,
                text="Завершить (продать выбранные партии)",
                command=self._finalize,
                fg_color="#2CC985",
                width=270,
            ).pack(side="left", padx=4)
            ctk.CTkButton(act, text="Отменить заказ", fg_color="#B00020", command=self._cancel, width=150).pack(
                side="right"
            )
        else:
            ctk.CTkButton(act, text="Экспорт PDF накладной", command=self._pdf, width=200).pack(side="left", padx=4)

        self._blocked = blocked
        self._buyer_menu = buyer_menu
        self._notes_txt = notes_txt
        self._meta = meta

        self._build_lines()
        self.grab_set()

    def _build_lines(self):
        for w in self._lines_holder.winfo_children():
            w.destroy()

        meta = self.db.get_order(self.order_id) or {}
        blocked = meta.get("status") in ("completed", "cancelled")

        top = ctk.CTkFrame(self._lines_holder, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))

        ctk.CTkLabel(top, text="Позиции заказа", font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")

        if not blocked:
            vars_list = [(v["name"], v["id"]) for v in self.db.get_all_varieties()]
            names = [n for n, _ in vars_list] or []
            combo = ctk.CTkComboBox(top, values=names, width=240)
            if names:
                combo.set(names[0])
            combo.pack(side="right", padx=4)

            qty_ent = ctk.CTkEntry(top, width=80)
            qty_ent.insert(0, "1")
            qty_ent.pack(side="right")

            def add_line():
                if not combo.get():
                    return
                vn = combo.get().strip()
                vid = next((vid for n, vid in vars_list if n == vn), None)
                if vid is None:
                    return
                try:
                    q = int(float(qty_ent.get()))
                    q = max(1, q)
                except ValueError:
                    q = 1
                self.db.add_order_line(self.order_id, vid, q)
                self.refresh()

            ctk.CTkButton(top, text="+ строка заказа", width=170, command=add_line).pack(side="right", padx=(8, 4))

        lines = self.db.get_order_lines(self.order_id)

        tbl = ctk.CTkScrollableFrame(self._lines_holder, height=520)
        tbl.pack(fill="both", expand=True)

        if not lines:
            ctk.CTkLabel(tbl, text="Нет строк — добавьте культуру и количество лотков.").pack(anchor="w", pady=8)

        for line in lines:
            lf = ctk.CTkFrame(tbl)
            lf.pack(fill="x", pady=5)

            ctk.CTkLabel(
                lf,
                text=(
                    f"Строка #{line['id']}: {line.get('variety_name')} · нужно {line['qty']} · "
                    f"шаблон цены {float(line.get('default_sale_price') or 0):.2f} ₽"
                ),
                anchor="w",
            ).pack(fill="x", padx=6)

            assigns = self.db.get_line_assignments(line["id"])
            if not assigns:
                ctk.CTkLabel(lf, text="  (пусто)", text_color="#888888").pack(anchor="w", padx=12)

            for a in assigns:
                rf = ctk.CTkFrame(lf, fg_color="transparent")
                rf.pack(fill="x")
                ctk.CTkLabel(
                    rf,
                    text=f"  • {a['lot_code']} — {float(a['unit_price']):.2f} ₽ · {a['lot_status']}",
                    anchor="w",
                ).pack(side="left", padx=12)

                if not blocked:
                    aid = int(a["id"])
                    ctk.CTkButton(rf, text="Отвязать", width=110, command=lambda x=aid: self._unlink(x)).pack(
                        side="right"
                    )

            if not blocked:
                lid = int(line["id"])
                ctk.CTkButton(lf, text="Подобрать лот", width=170, command=lambda x=lid: self._attach(x)).pack(
                    anchor="w", padx=6, pady=(4, 0)
                )

            if assigns and len(assigns) == line["qty"]:
                ctk.CTkLabel(lf, text="✔ готово", text_color="#2CC985").pack(anchor="w", padx=6)

            if not blocked:
                dlid = int(line["id"])
                ctk.CTkButton(
                    lf,
                    text="Удалить строку",
                    width=140,
                    fg_color="#616161",
                    command=lambda x=dlid: self._delete_line(x),
                ).pack(anchor="e", padx=6, pady=(4, 0))

    def refresh(self):
        self._meta = self.db.get_order(self.order_id)
        self._build_lines()
        if self.reload_callback:
            try:
                self.reload_callback()
            except Exception:
                pass

    def _attach(self, order_line_id: int):
        PickLotDialog(self, self.db, self.order_id, order_line_id, self.refresh)

    def _unlink(self, assignment_id: int):
        ok = messagebox.askyesno("Отвязать", "Снять партию с этого заказа?")
        if not ok:
            return
        self.db.remove_line_lot_assignment(int(assignment_id))
        self.refresh()

    def _delete_line(self, line_id: int):
        ok = messagebox.askyesno("Удалить", "Удалить строку заказа вместе с привязками?")
        if not ok:
            return
        self.db.delete_order_line(int(line_id))
        self.db.refresh_order_phase(self.order_id)
        self.refresh()

    def _pdf(self):
        try:
            path = export_order_waybill_pdf(self.db, self.order_id)
            messagebox.showinfo("PDF", f"Файл сохранён:\n{path}")
            try:
                os.startfile(path)  # type: ignore[attr-defined]
            except Exception:
                pass
        except Exception as exc:
            messagebox.showerror("Ошибка", str(exc))

    def _finalize(self):
        ok, err = self.db.complete_order_sale(self.order_id)
        if not ok:
            messagebox.showerror("Ошибка", err)
            return
        messagebox.showinfo("Готово", "Партии проведены как проданные по этому заказу.")
        self.refresh()
        if self.reload_callback:
            self.reload_callback()

    def _cancel(self):
        ok = messagebox.askyesno("Отмена", "Отменить заказ и снять все привязки?")
        if not ok:
            return
        ok2, _ = self.db.cancel_order(self.order_id)
        if not ok2:
            messagebox.showerror("Ошибка", "Не удалось отменить.")
            return
        self.refresh()
        if self.reload_callback:
            self.reload_callback()
