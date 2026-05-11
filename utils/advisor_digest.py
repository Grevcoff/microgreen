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
    if target_slots_provider is None:

        def _default_tgt(d: Database) -> int:
            raw = d.get_setting("FLOW_TARGET_SLOTS", "12") or "12"
            try:
                v = max(1, int(raw))
            except ValueError:
                v = 12
            return v

        target_slots_provider = _default_tgt

    target_slots = target_slots_provider(db)

    hdr = datetime.now().strftime("%Y-%m-%d %H:%M") if include_timestamp else ""
    if include_timestamp:
        lines.append(f"📋 MicroGreen · поток и статусы\n{hdr}")
    else:
        lines.append("📋 MicroGreen · поток и статусы")

    varieties = db.get_all_varieties()
    sow_lines = []
    for v in varieties:
        vid = v["id"]
        cursor = db.conn.cursor()
        cursor.execute(
            """
            SELECT COUNT(*) FROM lots
            WHERE variety_id = ?
              AND status IN ('seeded','dark','light','growing','ready','harvested')
            """,
            (vid,),
        )
        n = cursor.fetchone()[0]
        if n < target_slots:
            sow_lines.append(f"  • {v['name']}: в цепочке {n}/{target_slots} лотков — засеять ≈ {target_slots - n} нов.")

    lots = db.get_all_lots()
    status_lines = []
    harvest_lines = []

    for lot in lots:
        if lot["status"] in ("sold", "written_off"):
            continue
        v = db.get_variety_by_id(lot["variety_id"])
        vname = v["name"] if v else "?"
        gd = int(v["growing_days"]) if v else 0
        days = _days_since(lot)
        left = gd - days
        code = lot["lot_code"]
        st = lot["status"]

        if st == "dark" and days >= 1:
            status_lines.append(
                f"  • {code} ({vname}): давно «темнота» ({days} дн.) — реком.: перевести на свет или дальше по этапу."
            )
        if st == "light" and days >= 1:
            status_lines.append(
                f"  • {code} ({vname}): на свету {days} дн. — можно перевести дальше по этапу."
            )

        if st in ("dark", "light", "growing") and left <= 0:
            harvest_lines.append(
                f"  • {code} ({vname}): по календарю готово (−{left} дн. до календаря) "
                f"— собрать или поставить «готов к продаже»."
            )

        if st == "ready":
            harvest_lines.append(
                f"  • {code} ({vname}): статус «готов к сбору» — соберите/проверьте продажу."
            )

        if st == "harvested":
            harvest_lines.append(
                f"  • {code} ({vname}): собран, не продан — оформите заказ или продажу."
            )

        if st == "growing" and gd and days >= max(1, gd - 1) and days < gd:
            status_lines.append(
                f"  • {code} ({vname}): скоро срок (~{gd - days} дн.) — проверить полив/свет, подготовить сбор."
            )

    if sow_lines:
        lines.append("\n🌱 Посевная «подушка» (удерживаем постоянное кол-во активных лотков на сорт):")
        lines.extend(sow_lines[:40])
        if len(sow_lines) > 40:
            lines.append(f"  …ещё строк: {len(sow_lines) - 40}")

    if status_lines:
        lines.append("\n➡️ Рекомендации по смене статуса:")
        lines.extend(sorted(set(status_lines))[:35])
        if len(status_lines) > 35:
            lines.append(f"  …ещё строк: {len(status_lines) - 35}")

    if harvest_lines:
        lines.append("\n🧺 Сбор / отгрузка:")
        lines.extend(sorted(set(harvest_lines))[:35])
        if len(harvest_lines) > 35:
            lines.append(f"  …ещё строк: {len(harvest_lines) - 35}")

    if len(lines) == 1:
        lines.append("\n✅ По текущим данным узких мест нет (или добавьте сорта и лотки).")

    msg = "\n".join(lines)
    if len(msg) > 4000:
        return msg[:3990] + "\n…(обрезано)"
    return msg
