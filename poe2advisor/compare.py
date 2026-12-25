"""Compare an item copied in-game with the currently equipped one."""
from __future__ import annotations

from dataclasses import dataclass, field

from .analysis import TWO_HANDED_BLOCKING_CLASSES, Analysis, weights_for
from .items import ITEM_CLASS_MAP, Item, extract_stats, infer_item_class, score


@dataclass
class Comparison:
    new: Item
    slot: str = ""
    current: Item | None = None
    diff: list = field(default_factory=list)  # [(key, new, cur, delta)]
    delta_score: float = 0.0
    verdict: str = "noslot"  # up | side | down | noslot | nobuild | blocked
    blocked_reason: str = ""


def compare(item: Item, analysis: Analysis | None) -> Comparison:
    c = Comparison(new=item)
    slots, _cat = ITEM_CLASS_MAP.get(item.item_class, ([], ""))
    if not slots:
        return c
    if analysis is None:
        c.slot = slots[0]
        c.verdict = "nobuild"
        return c

    if (
        slots == ["Weapon 1"]
        and item.item_class not in TWO_HANDED_BLOCKING_CLASSES
        and item.item_class != "Bows"
        and "Weapon 2" not in analysis.blocked_slots
    ):
        w2 = analysis.build.items.get("Weapon 2")
        if w2:
            w2_cls = w2.item_class or infer_item_class(w2)
            w2_slots, _ = ITEM_CLASS_MAP.get(w2_cls, ([], ""))
            if w2_slots == ["Weapon 1"]:
                slots = ["Weapon 1", "Weapon 2"]

    usable_slots = [s for s in slots if s not in analysis.blocked_slots]
    if not usable_slots:
        c.slot = slots[0]
        c.verdict = "blocked"
        c.blocked_reason = analysis.blocked_slots.get(slots[0], "")
        return c

    w = weights_for(
        analysis.build,
        analysis.deficits,
        ci=analysis.ci,
        no_crit="Resolute Technique" in analysis.keystones,
    )
    new_stats = extract_stats(item)
    new_score = score(new_stats, w)
    # choose the unblocked slot whose current item is worst (e.g. the weaker ring)
    best = None
    for s in usable_slots:
        cur = analysis.build.items.get(s)
        cs = score(extract_stats(cur), w) if cur else 0.0
        if best is None or cs < best[1]:
            best = (s, cs, cur)
    c.slot, cur_score, c.current = best
    cur_stats = extract_stats(c.current)
    keys = [k for k in dict.fromkeys(list(new_stats) + list(cur_stats))
            if k != "total_ele_res" and (new_stats.get(k) or cur_stats.get(k))]
    if new_stats.get("total_ele_res") or cur_stats.get("total_ele_res"):
        keys.append("total_ele_res")
    for k in keys:
        n, o = new_stats.get(k, 0), cur_stats.get(k, 0)
        c.diff.append((k, n, o, n - o))
    c.delta_score = new_score - cur_score
    rel = c.delta_score / max(cur_score, 30)
    # Account for PoB2 overcap and penalize big drops on already-uncapped resistances
    overcap = getattr(analysis, "overcap", None) or {}
    res_loss = False
    for k in ("fire_res", "cold_res", "lightning_res"):
        cur_r = analysis.res.get(k, 75)
        eff_r = cur_r + overcap.get(k, 0.0)
        loss = cur_stats.get(k, 0) - new_stats.get(k, 0)
        if loss > 0:
            if eff_r >= 75 and eff_r - loss < 75:
                res_loss = True
            elif cur_r < 75 and loss >= 10:
                res_loss = True
    if rel > 0.12 and not res_loss:
        c.verdict = "up"
    elif rel < -0.12 or res_loss:
        c.verdict = "down"
    else:
        c.verdict = "side"
    return c
