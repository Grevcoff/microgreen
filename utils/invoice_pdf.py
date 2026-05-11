"""Печать накладной (PDF) для заказа."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import matplotlib

from database import Database
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle

_FONT_READY = False


def ensure_cyrillic_font() -> str:
    global _FONT_READY
    name = "MicroGreenDejaVu"
    if _FONT_READY:
        return name
    ttf_path = Path(matplotlib.matplotlib_fname()).parent / "fonts" / "ttf" / "DejaVuSans.ttf"
    if not ttf_path.exists():
        raise FileNotFoundError(f"Не найден шрифт DejaVu: {ttf_path}")
    pdfmetrics.registerFont(TTFont(name, str(ttf_path)))
    _FONT_READY = True
    return name


def export_order_waybill_pdf(db: Database, order_id: int, filename: Optional[str] = None) -> str:
    font = ensure_cyrillic_font()

    order = db.get_order(order_id)
    if not order:
        raise ValueError("Заказ не найден")

    rows = db.get_order_assignments_flat(order_id)
    os.makedirs("exports", exist_ok=True)
    title = filename or os.path.join("exports", f"nakladnaya_order_{order_id}.pdf")

    title_style = ParagraphStyle(
        name="title",
        fontName=font,
        fontSize=16,
        leading=20,
    )
    body = ParagraphStyle(
        name="body",
        fontName=font,
        fontSize=10,
        leading=13,
    )

    story: List = []
    story.append(Paragraph("Накладная (отгрузка микрозелени)", title_style))
    story.append(Spacer(1, 8))

    buyer_line = (
        f"Покупатель: <b>{order['buyer_name'] or '—'}</b>"
    )
    if order.get("buyer_contact"):
        buyer_line += f"<br/>Контакт: {order['buyer_contact']}"
    if order.get("buyer_is_wholesale"):
        buyer_line += "<br/>Тип: оптовый"
    buyer_line += f"<br/>Дата документа: {order.get('created_at') or ''}"
    if order.get("notes"):
        buyer_line += f"<br/>Комментарий: {order['notes']}"
    story.append(Paragraph(buyer_line.replace("\n", "<br/>"), body))
    story.append(Spacer(1, 10))

    if not rows:
        story.append(Paragraph("Подобранные лотки отсутствуют.", body))
    else:
        data = [["№", "Код партии", "Культура", "Цена, ₽", "Итого, ₽"]]
        total = 0.0
        for i, r in enumerate(rows, 1):
            price = float(r["unit_price"] or 0)
            total += price
            data.append(
                [
                    str(i),
                    str(r["lot_code"]),
                    str(r.get("variety_name") or ""),
                    f"{price:.2f}",
                    f"{price:.2f}",
                ]
            )

        tbl = Table(
            data,
            colWidths=[30, 100, 150, 80, 80],
            hAlign="LEFT",
        )
        tbl.setStyle(
            TableStyle(
                [
                    ("FONT", (0, 0), (-1, -1), font),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                    ("BOX", (0, 0), (-1, -1), 0.4, colors.black),
                    ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        story.append(tbl)
        story.append(Spacer(1, 10))
        story.append(
            Paragraph(
                f"<b>Всего к оплате: {total:.2f} ₽</b>",
                ParagraphStyle(name="total", fontName=font, fontSize=11, leading=14),
            )
        )

    doc = SimpleDocTemplate(title, title="Накладная")
    doc.build(story)
    return os.path.abspath(title)
