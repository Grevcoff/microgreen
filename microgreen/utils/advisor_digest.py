"""Рекомендации по потоку: статусы, сбор, посевная «подушка»."""
from __future__ import annotations

from datetime import datetime
from typing import List, Callable

from database import Database


def _days_since(lot_row) -> int:
    sow = datetime.strptime(lot_row["sow_datetime"], "%Y-%m-%d %H:%M:%S")
    return (datetime.now() - sow).days


def build_microgreen_digest(
    db: Database,
    *,
    include_timestamp: bool = True,
    target_slots_provider: Callable[[Database], int] | None = None,
) -> str:
    lines: List[str] = []

    # Заголовок + время (для дедупликации)
    hdr = datetime.now().strftime("%Y-%m-%d %H:%M") if include_timestamp else ""
    if include_timestamp:
        lines.append(f"🌱 Микрозелень · Статусы\n{hdr}")
    else:
        lines.append("🌱 Микрозелень · Статусы")

    lines.append("")

    varieties = db.get_all_varieties()
    results = []
    total_ready_all = 0

    for v in varieties:
        vid = v["id"]
        vname = v["name"]

        cursor = db.conn.cursor()

        # 1. Засеяно (все активные, кроме готовых и проданных)
        cursor.execute(
            "SELECT COUNT(*) FROM lots WHERE variety_id = ? AND status IN ('seeded','dark','light','growing')",
            (vid,),
        )
        sown_count = cursor.fetchone()[0]

        # 2. Готово к продаже
        cursor.execute(
            "SELECT COUNT(*) FROM lots WHERE variety_id = ? AND status IN ('ready','harvested')",
            (vid,),
        )
        ready_count = cursor.fetchone()[0]

        # Пропускаем пустые сорта
        if sown_count == 0 and ready_count == 0:
            continue

        total_ready_all += ready_count

        # Эмодзи для наглядности (можно настроить под свои культуры)
        if "редис" in vname.lower():
            emoji = "🫜"
        elif "горох" in vname.lower():
            emoji = "🫛"
        elif "мангольд" in vname.lower():
            emoji = "🌿"
        elif "амарант" in vname.lower():
            emoji = ""
        elif "подсолнечник" in vname.lower():
            emoji = "🌻"
        elif "бораго" in vname.lower():
            emoji = "💙"
        elif "настурция" in vname.lower():
            emoji = "🌺"
        else:
            emoji = "🌱"  # Универсальный для всех остальных

        results.append({
            "name": vname,
            "emoji": emoji,
            "sown": sown_count,
            "ready": ready_count,
            "has_ready": ready_count > 0
        })

    # Сортировка: сначала те, у которых есть готовая продукция
    results.sort(key=lambda x: (not x["has_ready"], x["name"]))

    for r in results:
        lines.append(f"{r['emoji']} {r['name']}:")
        lines.append(f"   📦 Засеяно: {r['sown']} лотков")
        lines.append(f"   ✅ Готово к продаже: {r['ready']} лотка")
        lines.append("")

    # Итог по отгрузке
    if total_ready_all > 0:
        lines.append("─────────────")
        lines.append(f"🎯 Всего готово к отгрузке: {total_ready_all} лотка")

    if len(lines) == 1:
        lines.append("\n✅ По текущим данным узких мест нет (или добавьте сорта и лотки).")

    msg = "\n".join(lines)
    if len(msg) > 4000:
        return msg[:3990] + "\n…(обрезано)"
    return msg