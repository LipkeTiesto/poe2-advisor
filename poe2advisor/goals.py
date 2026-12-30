"""Prioritized upgrade goals checklist (AI-generated, rule fallback, and user-created)."""
from __future__ import annotations

import json
import logging
import uuid
from dataclasses import asdict, dataclass

from . import config
from .items import STAT_LABELS

log = logging.getLogger(__name__)

VALID_CATEGORIES = ("gear", "skills", "passives", "defences", "other")


@dataclass
class Goal:
    id: str
    title: str
    details: str = ""
    category: str = "gear"  # gear | skills | passives | defences | other
    priority: int = 2  # 1 = urgent, 2 = important, 3 = nice-to-have
    slot: str = ""
    done: bool = False
    source: str = "ai"  # ai | rules | user


def new_goal(
    title: str,
    category: str = "other",
    priority: int = 2,
    details: str = "",
    slot: str = "",
    source: str = "user",
) -> Goal:
    cat = category if category in VALID_CATEGORIES else "other"
    try:
        prio = max(1, min(3, int(priority)))
    except (TypeError, ValueError):
        prio = 2
    return Goal(
        id=uuid.uuid4().hex[:10],
        title=title.strip()[:160],
        details=details.strip()[:400],
        category=cat,
        priority=prio,
        slot=slot.strip()[:40],
        done=False,
        source=source if source in ("ai", "rules", "user") else "user",
    )


def sort_goals(goals: list[Goal]) -> list[Goal]:
    return sorted(goals, key=lambda g: (g.done, g.priority, 0 if g.source == "user" else 1))


def load(path=None) -> list[Goal]:
    p = path if path is not None else config.goals_path()
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        fields = set(Goal.__dataclass_fields__.keys())
        out = []
        for item in raw:
            if isinstance(item, dict) and item.get("title"):
                g = Goal(**{k: v for k, v in item.items() if k in fields})
                if g.category not in VALID_CATEGORIES:
                    g.category = "other"
                g.priority = max(1, min(3, int(g.priority or 2)))
                out.append(g)
        return sort_goals(out)
    except Exception as exc:
        log.warning("Failed to load goals from %s: %s", p, exc)
        return []


def save(goals: list[Goal], path=None) -> None:
    payload = [asdict(g) for g in sort_goals(goals)]
    target = path if path is not None else config.goals_path()
    config.atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2))


def from_ai_spec(spec: list) -> list[Goal]:
    out: list[Goal] = []
    for item in spec or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        out.append(new_goal(
            title=title,
            category=str(item.get("category") or "gear").lower(),
            priority=item.get("priority", 2),
            details=str(item.get("details") or ""),
            slot=str(item.get("slot") or ""),
            source="ai",
        ))
    return out


def from_rules(analysis, lang: str = "uk") -> list[Goal]:
    """Build concrete fallback goals from rule-based Analysis."""
    uk = lang != "en"
    out: list[Goal] = []

    res_issues = [i for i in analysis.issues if i.key == "res_uncapped"]
    if res_issues:
        caps = [int(i.params.get("cap", 75)) for i in res_issues]
        max_cap = max(caps)
        cap_txt = f"{max_cap}%" if len(set(caps)) == 1 else f"75–{max_cap}%"
        parts = [f"{STAT_LABELS.get(i.params['res'], i.params['res'])} (−{i.params['missing']:g}%)" for i in res_issues]
        slot = analysis.slots[0].slot if analysis.slots else ""
        out.append(new_goal(
            title=f"Підтягнути резисти до капу {cap_txt}" if uk else f"Cap elemental resistances at {cap_txt}",
            details=("Бракує: " if uk else "Missing: ") + ", ".join(parts),
            category="defences",
            priority=1,
            slot=slot,
            source="rules",
        ))

    for i in analysis.issues:
        if i.key == "empty_slot":
            s = i.params["slot"]
            out.append(new_goal(
                title=(f"Заповнити порожній слот {s}" if uk else f"Fill empty slot: {s}"),
                details=("Знайди предмет із Life/ES та резистами" if uk else "Look for Life/ES and resistances"),
                category="gear",
                priority=1,
                slot=s,
                source="rules",
            ))
            break

    if analysis.slots:
        weak = analysis.slots[0]
        if weak.item is not None:
            out.append(new_goal(
                title=(f"Оновити {weak.slot} (найслабший слот)" if uk else f"Upgrade {weak.slot} (weakest slot)"),
                details=(f"Зараз: {weak.item.title}" if uk else f"Current: {weak.item.title}"),
                category="gear",
                priority=2,
                slot=weak.slot,
                source="rules",
            ))

    for i in analysis.issues:
        if i.key == "low_pool":
            out.append(new_goal(
                title=("Підняти Life / Energy Shield" if uk else "Increase Life / Energy Shield"),
                details=(
                    f"Зараз {i.params['pool']:g}, орієнтир ~{i.params['expected']:g}"
                    if uk else f"Currently {i.params['pool']:g}, target ~{i.params['expected']:g}"
                ),
                category="defences",
                priority=1 if i.severity >= 3 else 2,
                source="rules",
            ))
            break

    for i in analysis.issues:
        if i.key == "no_supports":
            sk = i.params["skill"]
            out.append(new_goal(
                title=(f"Додати support-геми до {sk}" if uk else f"Add support gems to {sk}"),
                details=("Скіл без жодного сапорта втрачає багато шкоди/користі" if uk else "Skill currently has no supports"),
                category="skills",
                priority=2,
                source="rules",
            ))
            break

    for i in analysis.issues:
        if i.key == "few_supports":
            sk = i.params["skill"]
            out.append(new_goal(
                title=(f"Розширити лінки {sk} до {i.params['target']} сапортів" if uk else f"Expand {sk} to {i.params['target']} supports"),
                details=(
                    f"Зараз {i.params['have']} — використай {i.params['orb']}"
                    if uk else f"Currently {i.params['have']} — use a {i.params['orb']}"
                ),
                category="skills",
                priority=2,
                source="rules",
            ))
            break

    for i in analysis.issues:
        if i.key == "empty_sockets":
            s = i.params["slot"]
            cnt = i.params["count"]
            out.append(new_goal(
                title=(f"Вставити руни у {s}" if uk else f"Socket runes in {s}"),
                details=(f"Порожніх сокетів: {cnt}" if uk else f"{cnt} empty rune socket(s)"),
                category="gear",
                priority=3,
                slot=s,
                source="rules",
            ))
            break

    for i in analysis.issues:
        if i.key == "spirit_free":
            out.append(new_goal(
                title=("Використати вільний Spirit" if uk else "Use unreserved Spirit"),
                details=(
                    f"Вільно {i.params['value']:g} Spirit — додай ауру або persistent buff"
                    if uk else f"{i.params['value']:g} Spirit free — add an aura or persistent buff"
                ),
                category="skills",
                priority=3,
                source="rules",
            ))
            break

    return sort_goals(out)[:6]


def merge_generated(existing: list[Goal], incoming: list[Goal]) -> list[Goal]:
    """Keep user goals and completed goals; replace active generated goals."""
    kept = [g for g in existing if g.source == "user" or g.done]
    done_titles = {g.title.strip().lower() for g in kept if g.done}
    user_titles = {g.title.strip().lower() for g in kept if g.source == "user"}
    blocked = done_titles | user_titles
    fresh = [g for g in incoming if g.title.strip().lower() not in blocked]
    return sort_goals(kept + fresh)
