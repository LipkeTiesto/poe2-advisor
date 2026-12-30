"""Passive tree data (downloaded from the PoB2 repo and cached)."""
from __future__ import annotations

import json
import logging
import math
import re
import time
from collections import deque
from dataclasses import dataclass, field, replace

import requests

from .config import USER_AGENT, atomic_write_text, cache_dir

log = logging.getLogger(__name__)

RAW = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev/src/TreeData/{ver}/tree.json"
FALLBACK_VERSIONS = ["1_0", "0_5", "0_4", "0_3"]
CACHE_TTL = 7 * 86400  # 7 days
DEFAULT_ORBIT_RADII = [0, 82, 164, 334, 488, 657, 839, 250, 1076, 1320]
DEFAULT_SKILLS_PER_ORBIT = [1, 12, 24, 24, 72, 72, 72, 24, 72, 144]
_NUM_RE = re.compile(r"([+-]?\d+(?:\.\d+)?)")

CLASS_ASCENDANCIES: dict[str, tuple[str, ...]] = {
    "Ranger": ("Deadeye", "Pathfinder"),
    "Huntress": ("Amazon", "Spirit Walker", "Ritualist"),
    "Warrior": ("Titan", "Warbringer", "Smith of Kitava"),
    "Duelist": ("Master at Arms", "Knight"),
    "Mercenary": ("Tactician", "Witchhunter", "Gemling Legionnaire"),
    "Druid": ("Oracle", "Shaman"),
    "Witch": ("Infernalist", "Blood Mage", "Lich", "Abyssal Lich"),
    "Sorceress": ("Stormweaver", "Chronomancer", "Disciple of Varashta"),
    "Shadow": ("Assassin", "Infiltrator"),
    "Monk": ("Martial Artist", "Invoker", "Acolyte of Chayula"),
}
_PLACEHOLDER_CLASS_NAMES = {"", "exile", "none", "unknown", "-", "—"}


def _build_class_maps(tree: Tree | None = None) -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    class_canon: dict[str, str] = {}
    asc_canon: dict[str, str] = {}
    asc_to_class: dict[str, str] = {}
    for cls, ascs in CLASS_ASCENDANCIES.items():
        class_canon[cls.lower()] = cls
        for asc in ascs:
            asc_canon[asc.lower()] = asc
            asc_to_class[asc.lower()] = cls
    if tree is not None:
        for c in getattr(tree, "classes", None) or []:
            cname = str((c or {}).get("name") or "").strip()
            if cname:
                class_canon.setdefault(cname.lower(), cname)
                for an in (c or {}).get("ascendancies") or []:
                    aname = str(an or "").strip()
                    if aname:
                        asc_canon.setdefault(aname.lower(), aname)
                        asc_to_class.setdefault(aname.lower(), class_canon[cname.lower()])
        for a in getattr(tree, "ascendancies", None) or []:
            aname = str((a or {}).get("name") or "").strip()
            cname = str((a or {}).get("class_name") or "").strip()
            if aname:
                asc_canon.setdefault(aname.lower(), aname)
                if cname:
                    class_canon.setdefault(cname.lower(), cname)
                    asc_to_class.setdefault(aname.lower(), class_canon[cname.lower()])
    return class_canon, asc_canon, asc_to_class


def normalize_class_ascendancy(
    class_name: str = "",
    ascendancy: str = "",
    tree: Tree | None = None,
    nodes: list[int] | None = None,
) -> tuple[str, str]:
    """Return canonical (class_name, ascendancy), handling ascendancy-in-class from Client.txt/OAuth/screenshots."""
    class_canon, asc_canon, asc_to_class = _build_class_maps(tree)
    raw_cls = str(class_name or "").strip()
    raw_asc = str(ascendancy or "").strip()
    cls_clean = "" if raw_cls.lower() in _PLACEHOLDER_CLASS_NAMES else raw_cls
    asc_clean = "" if raw_asc.lower() in _PLACEHOLDER_CLASS_NAMES else raw_asc

    cls_l = cls_clean.lower()
    asc_l = asc_clean.lower()
    eff_cls = cls_clean
    eff_asc = asc_clean

    # 1. If ascendancy is actually a base class name, move/clear it
    if asc_l and asc_l in class_canon and asc_l not in asc_canon:
        if not eff_cls or cls_l == asc_l:
            eff_cls = class_canon[asc_l]
        eff_asc = ""
        asc_l = ""
        cls_l = eff_cls.lower()

    # 2. If class_name is actually a known Ascendancy (e.g. Client.txt / GGG API puts "Titan" in class)
    if cls_l and cls_l in asc_canon:
        canon_cls_as_asc = asc_canon[cls_l]
        if asc_l and asc_l in asc_canon and asc_l != cls_l:
            eff_asc = asc_canon[asc_l]
            eff_cls = asc_to_class.get(asc_l, "")
        else:
            eff_asc = canon_cls_as_asc
            eff_cls = asc_to_class.get(cls_l, "")
    elif asc_l and asc_l in asc_canon:
        # 3. Canonicalize ascendancy and derive its parent base class
        eff_asc = asc_canon[asc_l]
        parent = asc_to_class.get(asc_l, "")
        if parent:
            eff_cls = parent
    elif cls_l and cls_l in class_canon:
        # 4. Canonicalize base class
        eff_cls = class_canon[cls_l]

    # 5. Infer ascendancy from allocated ascendancy nodes if still unset
    if not eff_asc and tree is not None and nodes:
        for raw_nid in nodes:
            if not str(raw_nid).isdigit():
                continue
            node = tree.nodes.get(int(raw_nid))
            if node and node.ascendancy:
                na_l = node.ascendancy.lower()
                eff_asc = asc_canon.get(na_l, node.ascendancy)
                parent = asc_to_class.get(na_l, "")
                if parent:
                    eff_cls = parent
                break

    return eff_cls, eff_asc


def format_variant_option_label(opt: dict, all_opts: list[dict]) -> str:
    """Return a unique display label for a variant option, disambiguating duplicate names."""
    name = str((opt or {}).get("name") or "").strip()
    if not all_opts:
        return name
    same_name_count = sum(1 for o in all_opts if str((o or {}).get("name") or "").strip() == name)
    if same_name_count <= 1:
        return name
    opt_stats = [str(s or "").strip() for s in ((opt or {}).get("stats") or []) if str(s or "").strip()]
    other_stats_sets = [
        {str(s or "").strip() for s in ((o or {}).get("stats") or []) if str(s or "").strip()}
        for o in all_opts
        if o is not opt
    ]
    shared_by_all = set.intersection(*([set(opt_stats)] + other_stats_sets)) if other_stats_sets else set()
    unique_stats = [s for s in opt_stats if s not in shared_by_all]
    for s in unique_stats:
        if s.startswith("Grants Skill:"):
            skill_name = s.split(":", 1)[1].strip()
            if skill_name:
                return f"{name} — {skill_name}" if name else skill_name
    if unique_stats:
        return f"{name} — {unique_stats[0]}" if name else unique_stats[0]
    return name


def _get_variant(node_variants: dict | None, node_id: int) -> int | None:
    if not node_variants:
        return None
    val = node_variants.get(node_id)
    if val is None:
        val = node_variants.get(str(node_id))
    if val is None:
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


@dataclass
class Node:
    id: int
    name: str
    stats: list
    kind: str  # normal | notable | keystone | jewel | ascendancy | start
    ascendancy: str = ""
    x: float = 0.0
    y: float = 0.0
    group: int = 0
    orbit: int = 0
    orbit_index: int = 0
    classes_start: list = field(default_factory=list)
    is_attribute: bool = False
    hidden: bool = False
    is_hide_connection: bool = False
    switch_options: dict = field(default_factory=dict)
    is_anoint_only: bool = False
    is_multiple_choice: bool = False
    is_multiple_choice_option: bool = False
    unlock_nodes: list = field(default_factory=list)
    variant_req: dict | None = None
    variant_options: list = field(default_factory=list)


class Tree:
    def __init__(self, data: dict):
        self.version: str = ""
        self.nodes: dict[int, Node] = {}
        self.adj: dict[int, set] = {}
        self.classes: list[dict] = []
        raw_asc_meta: list[dict] = []
        for c in data.get("classes") or []:
            if not isinstance(c, dict):
                continue
            cname = str(c.get("name") or "").strip()
            if not cname:
                continue
            ascs: list[str] = []
            for a in c.get("ascendancies") or []:
                if not isinstance(a, dict):
                    continue
                aname = str(a.get("name") or "").strip()
                if not aname:
                    continue
                ascs.append(aname)
                bg = a.get("background") if isinstance(a.get("background"), dict) else {}
                raw_asc_meta.append({
                    "name": aname,
                    "id": str(a.get("id") or aname),
                    "class_name": cname,
                    "replace": str(a.get("replace") or ""),
                    "replace_by": str(a.get("replaceBy") or ""),
                    "x": float(bg["x"]) if bg.get("x") is not None else None,
                    "y": float(bg["y"]) if bg.get("y") is not None else None,
                })
            self.classes.append({"name": cname, "ascendancies": ascs})

        groups = data.get("groups")
        constants = data.get("constants") or {}
        orbit_radii = constants.get("orbitRadii") or DEFAULT_ORBIT_RADII
        orbit_angles = constants.get("orbitAnglesByOrbit") or []
        skills_per_orbit = constants.get("skillsPerOrbit") or DEFAULT_SKILLS_PER_ORBIT

        def _get_group(gid: int):
            if isinstance(groups, list):
                if 1 <= gid <= len(groups):
                    return groups[gid - 1]
                return None
            if isinstance(groups, dict):
                return groups.get(str(gid)) or groups.get(gid)
            return None

        raw_nodes = data.get("nodes") or {}
        for k, v in raw_nodes.items():
            if not str(k).isdigit() or not isinstance(v, dict):
                continue
            # Decorative wheel-center mastery icons — NOT allocatable passives
            if v.get("isOnlyImage"):
                continue
            nid = int(k)
            classes_start = [str(x) for x in (v.get("classesStart") or []) if x]
            kind = "normal"
            if v.get("isKeystone"):
                kind = "keystone"
            elif v.get("isNotable"):
                kind = "notable"
            elif v.get("isJewelSocket"):
                kind = "jewel"
            elif v.get("classStartIndex") is not None or v.get("isAscendancyStart") or classes_start:
                kind = "start"

            gid = int(v.get("group") or 0)
            orbit = int(v.get("orbit") or 0)
            oidx = int(v.get("orbitIndex") or 0)
            nx = float(v.get("x") or 0.0)
            ny = float(v.get("y") or 0.0)
            if gid:
                grp = _get_group(gid)
                if isinstance(grp, dict) and "x" in grp and "y" in grp:
                    r = float(orbit_radii[orbit]) if 0 <= orbit < len(orbit_radii) else 0.0
                    if (
                        0 <= orbit < len(orbit_angles)
                        and isinstance(orbit_angles[orbit], list)
                        and 0 <= oidx < len(orbit_angles[orbit])
                    ):
                        angle = float(orbit_angles[orbit][oidx])
                    else:
                        spo = skills_per_orbit[orbit] if 0 <= orbit < len(skills_per_orbit) else 1
                        angle = 2.0 * math.pi * oidx / max(1, spo)
                    nx = float(grp["x"]) + math.sin(angle) * r
                    ny = float(grp["y"]) - math.cos(angle) * r

            switch_options: dict[str, dict] = {}
            if v.get("isSwitchable") and isinstance(v.get("options"), dict):
                for opt_key, opt_val in v["options"].items():
                    if not isinstance(opt_val, dict):
                        continue
                    opt_stats = opt_val.get("stats")
                    switch_options[str(opt_key)] = {
                        "name": str(opt_val.get("name") or ""),
                        "stats": list(opt_stats) if isinstance(opt_stats, list) else None,
                        "ascendancy": str(opt_val.get("ascendancyName") or ""),
                    }

            sid_lower = str(v.get("stringId") or "").lower()
            ov_unalloc = str((v.get("nodeOverlay") or {}).get("unalloc") or "").lower()
            is_anoint_only = ("deliriumanoint" in sid_lower) or ("anoint" in ov_unalloc)

            raw_uc = v.get("unlockConstraint")
            unlock_nodes = [
                int(x) for x in (raw_uc.get("nodes") or [])
                if x is not None and str(x).isdigit()
            ] if isinstance(raw_uc, dict) else []

            raw_vr = v.get("variantRequirement")
            variant_req = None
            if isinstance(raw_vr, dict) and str(raw_vr.get("nodeId") or "").isdigit():
                eff_raw = raw_vr.get("effectId")
                variant_req = {
                    "node_id": int(raw_vr["nodeId"]),
                    "effect_id": int(eff_raw) if eff_raw is not None and str(eff_raw).isdigit() else None,
                }

            variant_options: list[dict] = []
            if v.get("isMultipleChoiceVariant") and isinstance(v.get("options"), list):
                for opt in v["options"]:
                    if not isinstance(opt, dict):
                        continue
                    eid_raw = opt.get("effectId")
                    if eid_raw is None or not str(eid_raw).isdigit():
                        continue
                    variant_options.append({
                        "effect_id": int(eid_raw),
                        "name": str(opt.get("name") or ""),
                        "stats": list(opt.get("stats") or []),
                    })

            is_hidden = bool(v.get("sinister") or v.get("isQuestReward"))

            self.nodes[nid] = Node(
                nid,
                str(v.get("name") or ""),
                list(v.get("stats") or []),
                kind,
                str(v.get("ascendancyName") or ""),
                x=nx,
                y=ny,
                group=gid,
                orbit=orbit,
                orbit_index=oidx,
                classes_start=classes_start,
                is_attribute=bool(v.get("isAttribute")),
                hidden=is_hidden,
                is_hide_connection=bool(v.get("isHideConnection")),
                switch_options=switch_options,
                is_anoint_only=is_anoint_only,
                is_multiple_choice=bool(v.get("isMultipleChoice")),
                is_multiple_choice_option=bool(v.get("isMultipleChoiceOption")),
                unlock_nodes=unlock_nodes,
                variant_req=variant_req,
                variant_options=variant_options,
            )
            self.adj.setdefault(nid, set())

        # Populate undirected adjacency graph for non-isOnlyImage nodes
        for nid in list(self.nodes.keys()):
            v = raw_nodes.get(str(nid)) or {}
            for c in v.get("connections", []) or []:
                cid = c.get("id") if isinstance(c, dict) else c
                if cid is None or not str(cid).isdigit():
                    continue
                cid_int = int(cid)
                if cid_int not in self.nodes:
                    continue
                self.adj[nid].add(cid_int)
                self.adj.setdefault(cid_int, set()).add(nid)
            for key in ("out", "in"):
                for cid in v.get(key, []) or []:
                    if cid is None or not str(cid).isdigit():
                        continue
                    cid_int = int(cid)
                    if cid_int not in self.nodes:
                        continue
                    self.adj[nid].add(cid_int)
                    self.adj.setdefault(cid_int, set()).add(nid)

        # Hide lineless anoint-only nodes (e.g. DeliriumAnoint_Paragon) from canvas/search/BFS
        # while keeping them in self.nodes for PoB2/OAuth decode.
        for n in self.nodes.values():
            if n.is_anoint_only and not self.adj.get(n.id):
                n.hidden = True

        # Deterministic fallback layout for minimal fixtures without group coordinates
        if self.nodes and all(n.x == 0.0 and n.y == 0.0 for n in self.nodes.values()):
            ordered = sorted(self.nodes.keys())
            count = len(ordered)
            if count == 1:
                self.nodes[ordered[0]].x = 0.0
                self.nodes[ordered[0]].y = 0.0
            else:
                radius = max(160.0, count * 28.0)
                for idx, nid in enumerate(ordered):
                    ang = 2.0 * math.pi * idx / count - math.pi / 2.0
                    self.nodes[nid].x = math.cos(ang) * radius
                    self.nodes[nid].y = math.sin(ang) * radius

        # Build visual connectors matching PassiveTree.lua:BuildConnector
        # Preserve raw directed owner -> target order so connection.orbit sign is exact!
        self.connectors: list[list] = []
        seen_pairs: set[tuple[int, int]] = set()

        def _add_connector(n1: Node, n2: Node, orb: int) -> None:
            if n1.id == n2.id:
                return
            if n1.ascendancy != n2.ascendancy:
                return
            if n1.classes_start or n2.classes_start:
                return
            if n1.is_hide_connection or n2.is_hide_connection:
                return
            if n1.hidden or n2.hidden:
                return
            pair = (n1.id, n2.id) if n1.id < n2.id else (n2.id, n1.id)
            if pair in seen_pairs:
                return
            seen_pairs.add(pair)

            if orb != 0 and abs(orb) < len(orbit_radii):
                r = float(orbit_radii[abs(orb)])
                dx = n2.x - n1.x
                dy = n2.y - n1.y
                dist = math.hypot(dx, dy)
                if 0.0 < dist < r * 2.0:
                    perp = math.sqrt(max(0.0, r * r - (dist * dist) / 4.0)) * (1.0 if orb > 0 else -1.0)
                    cx = n1.x + dx / 2.0 + perp * (dy / dist)
                    cy = n1.y + dy / 2.0 - perp * (dx / dist)
                    a1 = math.atan2(n1.y - cy, n1.x - cx)
                    a2 = math.atan2(n2.y - cy, n2.x - cx)
                    diff = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
                    if diff < 0.0:
                        a1 = a2
                        diff = -diff
                    self.connectors.append([
                        n1.id, n2.id,
                        round(cx, 1), round(cy, 1), round(r, 1),
                        round(a1, 4), round(a1 + diff, 4),
                    ])
                    return
            elif (
                orb == 0
                and n1.group > 0
                and n1.group == n2.group
                and n1.orbit == n2.orbit
                and 0 < n1.orbit < len(orbit_radii)
            ):
                grp = _get_group(n1.group)
                if isinstance(grp, dict) and "x" in grp and "y" in grp:
                    gx, gy = float(grp["x"]), float(grp["y"])
                    r = float(orbit_radii[n1.orbit])
                    a1 = math.atan2(n1.y - gy, n1.x - gx)
                    a2 = math.atan2(n2.y - gy, n2.x - gx)
                    diff = (a2 - a1 + math.pi) % (2.0 * math.pi) - math.pi
                    if diff < 0.0:
                        a1 = a2
                        diff = -diff
                    self.connectors.append([
                        n1.id, n2.id,
                        round(gx, 1), round(gy, 1), round(r, 1),
                        round(a1, 4), round(a1 + diff, 4),
                    ])
                    return

            self.connectors.append([n1.id, n2.id])

        for nid, n1 in self.nodes.items():
            v = raw_nodes.get(str(nid)) or {}
            raw_conns = v.get("connections") or []
            if raw_conns:
                for c in raw_conns:
                    if isinstance(c, dict):
                        cid = c.get("id")
                        orb = int(c.get("orbit") or 0)
                    else:
                        cid = c
                        orb = 0
                    if cid is None or not str(cid).isdigit():
                        continue
                    n2 = self.nodes.get(int(cid))
                    if n2 is not None:
                        _add_connector(n1, n2, orb)
            else:
                for key in ("out", "in"):
                    for cid in v.get(key, []) or []:
                        if cid is None or not str(cid).isdigit():
                            continue
                        n2 = self.nodes.get(int(cid))
                        if n2 is not None:
                            _add_connector(n1, n2, 0)

        self.edges: list[tuple[int, int]] = [(e[0], e[1]) for e in self.connectors]

        # Build class start hub descriptors (spokes omitted from self.connectors per PassiveTree.lua)
        self.class_starts: list[dict] = []
        for n in sorted(self.nodes.values(), key=lambda x: x.id):
            if not n.classes_start:
                continue
            linked = sorted(
                nb for nb in self.adj.get(n.id, ())
                if nb in self.nodes and not self.nodes[nb].ascendancy and not self.nodes[nb].hidden
            )
            self.class_starts.append({
                "id": n.id,
                "classes": list(n.classes_start),
                "x": round(n.x, 1),
                "y": round(n.y, 1),
                "linked": linked,
            })

        # Complete ascendancy metadata (fall back to node centroid if background coords absent)
        self.ascendancies: list[dict] = []
        seen_asc_names: set[str] = set()
        for meta in raw_asc_meta:
            aname = meta["name"]
            seen_asc_names.add(aname)
            ax, ay = meta["x"], meta["y"]
            if ax is None or ay is None:
                anodes = [n for n in self.nodes.values() if n.ascendancy == aname and not n.hidden]
                if anodes:
                    ax = sum(n.x for n in anodes) / len(anodes)
                    ay = sum(n.y for n in anodes) / len(anodes)
                else:
                    ax, ay = 0.0, 0.0
            self.ascendancies.append({
                "name": aname,
                "id": meta["id"],
                "class_name": meta["class_name"],
                "replace": meta["replace"],
                "replace_by": meta["replace_by"],
                "x": round(float(ax), 1),
                "y": round(float(ay), 1),
            })
        # Include any ascendancies referenced only on nodes (e.g. minimal test fixtures)
        extra_ascs = sorted({n.ascendancy for n in self.nodes.values() if n.ascendancy and n.ascendancy not in seen_asc_names})
        for aname in extra_ascs:
            anodes = [n for n in self.nodes.values() if n.ascendancy == aname and not n.hidden]
            ax = sum(n.x for n in anodes) / len(anodes) if anodes else 0.0
            ay = sum(n.y for n in anodes) / len(anodes) if anodes else 0.0
            self.ascendancies.append({
                "name": aname,
                "id": aname,
                "class_name": "",
                "replace": "",
                "replace_by": "",
                "x": round(float(ax), 1),
                "y": round(float(ay), 1),
            })

        main_nodes = [
            n for n in self.nodes.values()
            if not n.ascendancy and not n.hidden and not n.unlock_nodes and not n.variant_req
        ]
        coord_nodes = main_nodes or [n for n in self.nodes.values() if not n.hidden] or list(self.nodes.values())
        if coord_nodes:
            xs = [n.x for n in coord_nodes]
            ys = [n.y for n in coord_nodes]
            min_x, max_x = min(xs), max(xs)
            min_y, max_y = min(ys), max(ys)
            if min_x == max_x:
                min_x -= 100.0
                max_x += 100.0
            if min_y == max_y:
                min_y -= 100.0
                max_y += 100.0
            self.bounds = {
                "min_x": round(min_x, 1),
                "max_x": round(max_x, 1),
                "min_y": round(min_y, 1),
                "max_y": round(max_y, 1),
            }
        else:
            self.bounds = {
                "min_x": float(data.get("min_x") if data.get("min_x") is not None else -1000.0),
                "max_x": float(data.get("max_x") if data.get("max_x") is not None else 1000.0),
                "min_y": float(data.get("min_y") if data.get("min_y") is not None else -1000.0),
                "max_y": float(data.get("max_y") if data.get("max_y") is not None else 1000.0),
            }

    def is_node_unlocked(self, node: Node, allocated_set: set[int]) -> bool:
        if not node.unlock_nodes:
            return True
        return all(rid in allocated_set for rid in node.unlock_nodes)

    def is_variant_visible(self, node: Node, allocated_set: set[int], node_variants: dict | None = None) -> bool:
        if not node.variant_req:
            return True
        pid = node.variant_req["node_id"]
        req_eff = node.variant_req["effect_id"]
        chosen = _get_variant(node_variants, pid) if pid in allocated_set else None
        if req_eff is None:
            return chosen is None
        return chosen == req_eff or node.id in allocated_set

    def resolve_node(
        self,
        node: Node,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> tuple[str, list[str]]:
        """Return effective (name, stats) applying isSwitchable and isMultipleChoiceVariant overrides."""
        eff_name = node.name
        eff_stats = list(node.stats)
        opts = node.switch_options
        if opts:
            matched = False
            for candidate in (ascendancy, class_name):
                cand = str(candidate or "").strip().lower()
                if not cand:
                    continue
                for ok, ov in opts.items():
                    if ok.lower() == cand:
                        eff_name = ov.get("name") or node.name
                        eff_stats = list(ov["stats"]) if ov.get("stats") is not None else list(node.stats)
                        matched = True
                        break
                if matched:
                    break

        if node.variant_options:
            chosen = _get_variant(node_variants, node.id)
            if chosen is not None:
                opt = next((o for o in node.variant_options if o["effect_id"] == chosen), None)
                if opt is not None:
                    eff_name = format_variant_option_label(opt, node.variant_options) or eff_name
                    merged: list[str] = []
                    for st in eff_stats:
                        sl = str(st or "").strip()
                        if not sl or sl.startswith("Select ") or sl.startswith("Enables a set of passives"):
                            continue
                        if sl not in merged:
                            merged.append(sl)
                    for st in opt.get("stats") or []:
                        sl = str(st or "").strip()
                        if sl and sl not in merged:
                            merged.append(sl)
                    eff_stats = merged
            elif not eff_stats:
                choices = [
                    format_variant_option_label(o, node.variant_options)
                    for o in node.variant_options
                    if o.get("name")
                ]
                if choices:
                    eff_stats = [f"Choice: {' / '.join(choices)}"]
        elif not eff_stats and node.is_multiple_choice:
            choice_names: list[str] = []
            for nb in sorted(self.adj.get(node.id, ())):
                nb_node = self.nodes.get(nb)
                if nb_node and not nb_node.hidden and nb_node.ascendancy and nb_node.name and nb_node.stats:
                    if nb_node.name not in choice_names:
                        choice_names.append(nb_node.name)
            if choice_names:
                eff_stats = [f"Choice: {' / '.join(choice_names)}"]

        return eff_name, eff_stats

    def choice_group_children(self, node_id: int) -> list[int]:
        """Return sorted visible isMultipleChoiceOption neighbor IDs for an isMultipleChoice hub node."""
        node = self.nodes.get(int(node_id))
        if not node or not node.is_multiple_choice:
            return []
        out: list[int] = []
        for nb in sorted(self.adj.get(node.id, ())):
            nb_node = self.nodes.get(nb)
            if nb_node and not nb_node.hidden and nb_node.is_multiple_choice_option:
                out.append(nb_node.id)
        return out

    def choice_group_siblings(self, node_id: int) -> list[int]:
        """Return other visible option IDs sharing an isMultipleChoice parent with node_id."""
        node = self.nodes.get(int(node_id))
        if not node or not node.is_multiple_choice_option:
            return []
        siblings: set[int] = set()
        for parent_id in self.adj.get(node.id, ()):
            parent = self.nodes.get(parent_id)
            if not parent or not parent.is_multiple_choice:
                continue
            for child_id in self.choice_group_children(parent.id):
                if child_id != node.id:
                    siblings.add(child_id)
        return sorted(siblings)

    def _node_belongs_to_asc(self, node: Node, ascendancy: str) -> bool:
        al = str(ascendancy or "").strip().lower()
        if not al:
            return not node.ascendancy
        if node.ascendancy.lower() == al:
            return True
        if node.switch_options:
            return any(k.lower() == al for k in node.switch_options)
        return False

    def class_start_node(self, class_name: str) -> int | None:
        cl = str(class_name or "").strip().lower()
        if not cl:
            return None
        for n in self.nodes.values():
            if n.kind == "start" and not n.ascendancy:
                if any(cs.lower() == cl for cs in n.classes_start) or n.name.lower() == cl:
                    return n.id
        return None

    def ascendancy_start_node(self, ascendancy: str) -> int | None:
        al = str(ascendancy or "").strip().lower()
        if not al:
            return None
        for n in self.nodes.values():
            if n.kind == "start" and self._node_belongs_to_asc(n, al):
                return n.id
        return None

    def describe(
        self,
        ids,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> dict:
        out = {
            "keystone": [],
            "notable": [],
            "ascendancy": [],
            "jewel": 0,
            "small": 0,
            "ascendancy_small": 0,
        }
        for i in ids:
            n = self.nodes.get(int(i))
            if not n:
                continue
            eff_name, eff_stats = self.resolve_node(
                n,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            rnode = replace(n, name=eff_name, stats=eff_stats)
            if n.ascendancy and n.kind in ("notable", "keystone"):
                out["ascendancy"].append(rnode)
            elif n.kind == "keystone":
                out["keystone"].append(rnode)
            elif n.kind == "notable":
                out["notable"].append(rnode)
            elif n.kind == "jewel":
                out["jewel"] += 1
            elif n.kind == "normal" and n.ascendancy:
                out["ascendancy_small"] += 1
            elif n.kind == "normal" and not n.ascendancy:
                out["small"] += 1
        return out

    def nearby_unallocated(
        self,
        allocated,
        max_dist: int = 4,
        limit: int = 40,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> list:
        """Notables/keystones reachable within max_dist steps from the allocated tree."""
        alloc = {int(x) for x in (allocated or []) if str(x).isdigit()}
        dist = {i: 0 for i in alloc if i in self.adj and not (self.nodes.get(i) and self.nodes[i].ascendancy)}
        eff_max_dist = max_dist
        if not dist and class_name:
            cls_start = self.class_start_node(class_name)
            if cls_start is not None and cls_start in self.adj:
                dist = {cls_start: 0}
                eff_max_dist = max(max_dist, 6)
        q = deque(dist.keys())
        found = []
        while q:
            cur = q.popleft()
            d = dist[cur]
            if d >= eff_max_dist:
                continue
            for nb in self.adj.get(cur, ()):
                if nb in dist:
                    continue
                node = self.nodes.get(nb)
                if not node or node.hidden or node.ascendancy or node.kind == "start":
                    continue
                if not self.is_node_unlocked(node, alloc):
                    continue
                if not self.is_variant_visible(node, alloc, node_variants):
                    continue
                dist[nb] = d + 1
                q.append(nb)
                if node.kind in ("notable", "keystone"):
                    eff_name, eff_stats = self.resolve_node(
                        node,
                        class_name=class_name,
                        ascendancy=ascendancy,
                        node_variants=node_variants,
                    )
                    found.append((d + 1, replace(node, name=eff_name, stats=eff_stats)))
        found.sort(key=lambda x: x[0])
        return found[:limit]

    def available_ascendancy_nodes(
        self,
        allocated,
        ascendancy: str = "",
        class_name: str = "",
        node_variants: dict | None = None,
        limit: int = 12,
    ) -> list[tuple[int, Node]]:
        """Unallocated visible ascendancy notables/keystones/choice nodes with shortest point cost."""
        if not ascendancy:
            return []
        alloc = {int(x) for x in (allocated or []) if str(x).isdigit()}
        found: list[tuple[int, Node]] = []
        for n in self.nodes.values():
            if n.hidden or n.kind == "start" or n.id in alloc:
                continue
            if not self._node_belongs_to_asc(n, ascendancy):
                continue
            if n.kind not in ("notable", "keystone") and not n.is_multiple_choice and not n.variant_options:
                continue
            if not self.is_node_unlocked(n, alloc):
                continue
            if not self.is_variant_visible(n, alloc, node_variants):
                continue
            path = self.shortest_path(
                alloc,
                n.id,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            eff_name, eff_stats = self.resolve_node(
                n,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            found.append((len(path), replace(n, name=eff_name, stats=eff_stats)))
        found.sort(key=lambda x: (x[0], 0 if x[1].kind == "keystone" else 1, x[1].name.lower()))
        return found[:limit]

    def shortest_path_with_seed(
        self,
        allocated,
        target_id: int,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> tuple[int | None, list[int]]:
        """Return (seed_id, path) of unallocated non-start node IDs connecting tree to target_id."""
        target_id = int(target_id)
        target = self.nodes.get(target_id)
        if not target:
            return None, []
        alloc = {int(i) for i in (allocated or []) if int(i) in self.nodes}
        if target_id in alloc:
            return None, [target_id]

        eff_asc = target.ascendancy
        if ascendancy and target.switch_options and any(k.lower() == ascendancy.strip().lower() for k in target.switch_options):
            eff_asc = ascendancy.strip()

        if eff_asc:
            seeds = [nid for nid in alloc if self._node_belongs_to_asc(self.nodes[nid], eff_asc)]
            asc_start = self.ascendancy_start_node(eff_asc)
            if asc_start is not None and asc_start not in seeds:
                seeds.append(asc_start)
        else:
            seeds = [nid for nid in alloc if not self.nodes[nid].ascendancy]
            cls_start = self.class_start_node(class_name)
            if cls_start is not None and cls_start not in seeds:
                seeds.append(cls_start)

        if not seeds:
            return None, [target_id]

        parent: dict[int, int | None] = {s: None for s in seeds}
        q = deque(seeds)
        reached = False
        while q:
            cur = q.popleft()
            if cur == target_id:
                reached = True
                break
            for nb in sorted(self.adj.get(cur, ())):
                if nb in parent:
                    continue
                node = self.nodes.get(nb)
                if not node:
                    continue
                if node.hidden and nb != target_id and nb not in alloc:
                    continue
                if not self.is_node_unlocked(node, alloc) and nb not in alloc:
                    continue
                if not self.is_variant_visible(node, alloc, node_variants) and nb not in alloc:
                    continue
                if not self._node_belongs_to_asc(node, eff_asc):
                    continue
                parent[nb] = cur
                q.append(nb)

        if not reached:
            return None, [target_id]

        path: list[int] = []
        seed_id: int | None = None
        cur: int | None = target_id
        while cur is not None:
            prev = parent.get(cur)
            if prev is None:
                seed_id = cur
                break
            node = self.nodes.get(cur)
            if cur not in alloc and (not node or node.kind != "start"):
                path.append(cur)
            cur = prev
        path.reverse()
        if path:
            direct_prev = parent.get(path[0])
            if direct_prev is not None:
                seed_id = direct_prev
        return seed_id, path or [target_id]

    def shortest_path(
        self,
        allocated,
        target_id: int,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> list[int]:
        """Return shortest sequence of unallocated node IDs connecting tree to target_id."""
        _seed_id, path = self.shortest_path_with_seed(
            allocated,
            target_id,
            class_name=class_name,
            ascendancy=ascendancy,
            node_variants=node_variants,
        )
        return path

    def find_node_by_name(
        self,
        name: str,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
        variant_hint: str = "",
        allocated=None,
    ) -> tuple[Node | None, int | None, str]:
        """Find a visible passive node (or variant option) matching name with tie-breaking."""
        raw_q = str(name or "").strip()
        if not raw_q:
            return None, None, ""
        stripped_q = re.sub(r"\s*\([^)]*\)\s*$", "", raw_q).strip()
        queries = [raw_q.lower()]
        if stripped_q and stripped_q.lower() != raw_q.lower():
            queries.append(stripped_q.lower())
        vh_l = str(variant_hint or "").strip().lower()
        alloc_set = {int(x) for x in (allocated or []) if str(x).isdigit()}

        candidates: list[tuple[tuple, Node, int | None, str]] = []
        for n in self.nodes.values():
            if n.kind == "start" or n.hidden:
                continue
            if not self.is_node_unlocked(n, alloc_set) and n.id not in alloc_set:
                continue
            if not self.is_variant_visible(n, alloc_set, node_variants):
                continue

            eff_name, _eff_stats = self.resolve_node(
                n,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            match_exact: int | None = None
            var_eid: int | None = None
            var_label = ""

            name_cands: list[str] = [eff_name, n.name]
            if n.switch_options:
                for ck in (ascendancy, class_name):
                    ck_l = str(ck or "").strip().lower()
                    if not ck_l:
                        continue
                    for ok, ov in n.switch_options.items():
                        if ok.lower() == ck_l and ov.get("name"):
                            name_cands.append(str(ov["name"]))

            for q_idx, ql in enumerate(queries):
                if any(c.strip().lower() == ql for c in name_cands if c):
                    match_exact = 0 if q_idx == 0 else 0
                    break

            if match_exact is None and n.variant_options:
                for opt in n.variant_options:
                    oname = str(opt.get("name") or "").strip()
                    olabel = format_variant_option_label(opt, n.variant_options)
                    for ql in queries:
                        if (oname and oname.lower() == ql) or (olabel and olabel.lower() == ql):
                            match_exact = 0
                            var_eid = int(opt["effect_id"])
                            var_label = olabel or oname
                            break
                    if match_exact is not None:
                        break

            if match_exact is None:
                # Substring fallback for non-trivial queries (e.g. "Giant's Blood keystone")
                for ql in queries:
                    if len(ql) < 4:
                        continue
                    if any(ql in c.strip().lower() for c in name_cands if c and len(c.strip()) >= 4):
                        match_exact = 1
                        break
                    if n.variant_options:
                        for opt in n.variant_options:
                            oname = str(opt.get("name") or "").strip()
                            olabel = format_variant_option_label(opt, n.variant_options)
                            if (oname and ql in oname.lower()) or (olabel and ql in olabel.lower()):
                                match_exact = 1
                                var_eid = int(opt["effect_id"])
                                var_label = olabel or oname
                                break
                        if match_exact is not None:
                            break

            if match_exact is None:
                continue

            # Apply variant_hint when matched on parent node
            if var_eid is None and vh_l and n.variant_options:
                best_opt = None
                for opt in n.variant_options:
                    oname = str(opt.get("name") or "").strip()
                    olabel = format_variant_option_label(opt, n.variant_options)
                    if vh_l == oname.lower() or vh_l == olabel.lower():
                        best_opt = (int(opt["effect_id"]), olabel or oname)
                        break
                if best_opt is None:
                    for opt in n.variant_options:
                        oname = str(opt.get("name") or "").strip()
                        olabel = format_variant_option_label(opt, n.variant_options)
                        st_txt = " ".join(str(s) for s in (opt.get("stats") or [])).lower()
                        if vh_l in oname.lower() or vh_l in olabel.lower() or vh_l in st_txt:
                            best_opt = (int(opt["effect_id"]), olabel or oname)
                            break
                if best_opt is not None:
                    var_eid, var_label = best_opt

            belongs = 0 if (not n.ascendancy or self._node_belongs_to_asc(n, ascendancy)) else 1
            unalloc_rank = 0 if n.id not in alloc_set else 1
            kind_rank = 0 if n.kind in ("keystone", "notable") else 1
            path_cost = 0 if n.id in alloc_set else len(
                self.shortest_path(
                    alloc_set,
                    n.id,
                    class_name=class_name,
                    ascendancy=ascendancy,
                    node_variants=node_variants,
                )
            )
            rank = (match_exact, belongs, unalloc_rank, kind_rank, path_cost, n.id)
            candidates.append((rank, n, var_eid, var_label))

        if not candidates:
            return None, None, ""
        candidates.sort(key=lambda x: x[0])
        _r, node, var_eid, var_label = candidates[0]
        return node, var_eid, var_label

    def extract_passives_from_markdown(
        self,
        markdown: str,
        allocated=None,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
        limit: int = 5,
    ) -> list[dict]:
        """Extract recommended unallocated passive node names from free-form AI markdown."""
        text = str(markdown or "")
        if not text.strip():
            return []
        alloc_set = {int(x) for x in (allocated or []) if str(x).isdigit()}

        # Prefer the dedicated Passive tree section if present
        sec_m = re.search(
            r"(?im)^#{1,3}\s*[^\n]*(?:passive|пасив)[^\n]*\n(.*?)(?=^#{1,3}\s|\Z)",
            text,
            re.S,
        )
        scope = sec_m.group(1) if sec_m else text

        stopwords = {
            "armour", "evasion", "energy", "shield", "strength", "dexterity",
            "intelligence", "damage", "speed", "attack", "spell", "minion",
            "chaos", "fire", "cold", "lightning", "critical", "chance",
            "health", "life", "mana", "spirit", "block", "leech", "bleed",
            "poison", "ignite", "chill", "freeze", "shock", "power", "focus",
            "mastery", "weapon", "skill", "skills", "bonus", "range",
        }
        cand_map: dict[str, tuple[Node, int | None, str]] = {}
        for n in self.nodes.values():
            if n.hidden or n.kind == "start" or n.id in alloc_set:
                continue
            if n.ascendancy and ascendancy and not self._node_belongs_to_asc(n, ascendancy):
                continue
            if n.kind not in ("keystone", "notable") and not n.is_multiple_choice and not n.variant_options:
                continue
            if not self.is_node_unlocked(n, alloc_set):
                continue
            if not self.is_variant_visible(n, alloc_set, node_variants):
                continue
            eff_name, _ = self.resolve_node(
                n, class_name=class_name, ascendancy=ascendancy, node_variants=node_variants
            )
            for cname in (eff_name, n.name):
                cs = str(cname or "").strip()
                if len(cs) >= 5 and cs.lower() not in stopwords:
                    cand_map.setdefault(cs.lower(), (n, None, ""))
            if n.variant_options:
                for opt in n.variant_options:
                    oname = str(opt.get("name") or "").strip()
                    olabel = format_variant_option_label(opt, n.variant_options)
                    if len(oname) >= 5 and oname.lower() not in stopwords:
                        cand_map.setdefault(oname.lower(), (n, int(opt["effect_id"]), olabel or oname))

        hits: list[tuple[int, int, str, Node, int | None, str]] = []
        scope_l = scope.lower()
        for cl, (n, var_eid, var_label) in cand_map.items():
            if cl not in scope_l:
                continue
            m = re.search(rf"(?<![A-Za-z0-9']){re.escape(cl)}(?![A-Za-z0-9'])", scope, re.I)
            if m:
                hits.append((m.start(), -len(cl), m.group(0), n, var_eid, var_label))

        hits.sort(key=lambda x: (x[0], x[1]))
        chosen: list[dict] = []
        used_spans: list[tuple[int, int]] = []
        seen_keys: set[tuple[int, int | None]] = set()
        for pos, neg_len, matched_txt, n, var_eid, var_label in hits:
            span = (pos, pos - neg_len)
            if any(not (span[1] <= s[0] or span[0] >= s[1]) for s in used_spans):
                continue
            key = (n.id, var_eid)
            if key in seen_keys:
                continue
            seen_keys.add(key)
            used_spans.append(span)
            chosen.append({
                "name": matched_txt,
                "priority": len(chosen) + 1,
                "reason": "",
                "variant": var_label,
                "source": "markdown",
            })
            if len(chosen) >= limit:
                break
        return chosen

    def plan_recommendations(
        self,
        specs: list | None,
        allocated,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
        markdown_fallback: str = "",
        limit: int = 6,
    ) -> list[dict]:
        """Resolve AI passive recommendations into sequential BFS routes with edges and labels."""
        raw_specs = [s for s in (specs or []) if isinstance(s, dict)]
        if not raw_specs and markdown_fallback:
            raw_specs = self.extract_passives_from_markdown(
                markdown_fallback,
                allocated=allocated,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
                limit=min(limit, 5),
            )
        if not raw_specs:
            return []

        def _prio_key(item: tuple[int, dict]) -> tuple[int, int]:
            idx, sp = item
            try:
                p = int(sp.get("priority") or 2)
            except (TypeError, ValueError):
                p = 2
            return (p, idx)

        ordered = [sp for _i, sp in sorted(enumerate(raw_specs), key=_prio_key)]
        orig_alloc = [int(x) for x in (allocated or []) if str(x).isdigit() and int(x) in self.nodes]
        orig_alloc_set = set(orig_alloc)
        sim_alloc = list(orig_alloc)
        sim_variants = {
            int(k): int(v)
            for k, v in (node_variants or {}).items()
            if str(k).isdigit() and str(v).isdigit()
        }

        out: list[dict] = []
        seen_targets: set[tuple[int, int | None]] = set()
        for sp in ordered:
            target: Node | None = None
            var_eid: int | None = None
            var_label = ""

            raw_nid = sp.get("node_id") or sp.get("id")
            if raw_nid is not None and str(raw_nid).isdigit():
                cand = self.nodes.get(int(raw_nid))
                if cand and not cand.hidden and cand.kind != "start":
                    target = cand
                    raw_veid = sp.get("variant_effect_id")
                    if raw_veid is not None and str(raw_veid).isdigit() and cand.variant_options:
                        veid_i = int(raw_veid)
                        opt = next((o for o in cand.variant_options if o["effect_id"] == veid_i), None)
                        if opt:
                            var_eid = veid_i
                            var_label = format_variant_option_label(opt, cand.variant_options)
                    elif sp.get("variant") and cand.variant_options:
                        vh = str(sp.get("variant") or "").strip().lower()
                        for opt in cand.variant_options:
                            oname = str(opt.get("name") or "").strip()
                            olabel = format_variant_option_label(opt, cand.variant_options)
                            if vh in (oname.lower(), olabel.lower()) or vh in oname.lower() or vh in olabel.lower():
                                var_eid = int(opt["effect_id"])
                                var_label = olabel or oname
                                break

            if target is None:
                name_str = str(sp.get("name") or "").strip()
                if not name_str:
                    continue
                target, var_eid, var_label = self.find_node_by_name(
                    name_str,
                    class_name=class_name,
                    ascendancy=ascendancy,
                    node_variants=sim_variants,
                    variant_hint=str(sp.get("variant") or ""),
                    allocated=orig_alloc_set,
                )
            if target is None:
                continue

            key = (target.id, var_eid)
            if key in seen_targets:
                continue
            seen_targets.add(key)

            eff_asc = target.ascendancy or (
                ascendancy
                if ascendancy and target.switch_options and any(k.lower() == ascendancy.strip().lower() for k in target.switch_options)
                else ""
            )
            resolve_vars = dict(sim_variants)
            if var_eid is not None:
                resolve_vars[target.id] = var_eid
            eff_name, eff_stats = self.resolve_node(
                target,
                class_name=class_name,
                ascendancy=ascendancy or eff_asc,
                node_variants=resolve_vars,
            )
            display_name = var_label if var_label else eff_name

            try:
                prio = int(sp.get("priority") or 2)
            except (TypeError, ValueError):
                prio = 2
            reason = str(sp.get("reason") or "").strip()
            src = str(sp.get("source") or "ai")

            if target.id in orig_alloc_set:
                out.append({
                    "id": target.id,
                    "name": display_name,
                    "raw_name": target.name,
                    "kind": target.kind,
                    "ascendancy": target.ascendancy,
                    "stats": eff_stats,
                    "priority": prio,
                    "reason": reason,
                    "variant_effect_id": var_eid,
                    "variant_name": var_label,
                    "allocated": True,
                    "seed_id": None,
                    "path": [],
                    "path_names": [],
                    "edges": [],
                    "points": 0,
                    "source": src,
                })
            else:
                seed_id, path = self.shortest_path_with_seed(
                    sim_alloc,
                    target.id,
                    class_name=class_name,
                    ascendancy=eff_asc or ascendancy,
                    node_variants=sim_variants,
                )
                edges_out: list[list[int]] = []
                if path:
                    if seed_id is not None and seed_id in self.adj and path[0] in self.adj.get(seed_id, ()):
                        edges_out.append([seed_id, path[0]])
                    for i in range(len(path) - 1):
                        edges_out.append([path[i], path[i + 1]])
                path_names: list[str] = []
                for pid in path:
                    pn = self.nodes.get(pid)
                    if not pn:
                        path_names.append(f"#{pid}")
                        continue
                    if pid == target.id and var_label:
                        path_names.append(var_label)
                    else:
                        p_eff_name, _ = self.resolve_node(
                            pn,
                            class_name=class_name,
                            ascendancy=ascendancy or eff_asc,
                            node_variants=resolve_vars,
                        )
                        path_names.append(p_eff_name or f"#{pid}")

                for pid in path:
                    if pid not in sim_alloc:
                        sim_alloc.append(pid)
                if var_eid is not None:
                    sim_variants[target.id] = var_eid

                out.append({
                    "id": target.id,
                    "name": display_name,
                    "raw_name": target.name,
                    "kind": target.kind,
                    "ascendancy": target.ascendancy,
                    "stats": eff_stats,
                    "priority": prio,
                    "reason": reason,
                    "variant_effect_id": var_eid,
                    "variant_name": var_label,
                    "allocated": False,
                    "seed_id": seed_id,
                    "path": path,
                    "path_names": path_names,
                    "edges": edges_out,
                    "points": len(path),
                    "source": src,
                })
            if len(out) >= limit:
                break
        return out

    def search(
        self,
        query: str,
        kind: str = "",
        ascendancy: str = "",
        limit: int = 60,
        class_name: str = "",
        allocated=None,
        node_variants: dict | None = None,
    ) -> list[Node]:
        q = str(query or "").strip().lower()
        k_filter = str(kind or "").strip().lower()
        asc_filter = str(ascendancy or "").strip().lower()
        alloc_set = {int(x) for x in (allocated or []) if str(x).isdigit()}
        kind_rank = {"keystone": 0, "notable": 1, "jewel": 2, "normal": 3, "start": 4}
        hits: list[tuple[tuple, Node]] = []

        for n in self.nodes.values():
            if n.kind == "start" or n.hidden:
                continue
            if not self.is_node_unlocked(n, alloc_set) and n.id not in alloc_set:
                continue
            if not self.is_variant_visible(n, alloc_set, node_variants):
                continue
            if asc_filter and not self._node_belongs_to_asc(n, asc_filter):
                continue
            if k_filter:
                if k_filter == "ascendancy":
                    if not n.ascendancy:
                        continue
                elif n.kind != k_filter:
                    continue
            eff_name, eff_stats = self.resolve_node(
                n,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            name_l = eff_name.lower()
            stats_l = " ".join(eff_stats).lower()
            var_l = ""
            if n.variant_options:
                parts = []
                for o in n.variant_options:
                    if o.get("name"):
                        parts.append(o["name"])
                    parts.extend(o.get("stats") or [])
                var_l = " ".join(parts).lower()
            if q and q not in name_l and q not in stats_l and q not in var_l:
                continue
            if not q:
                match_rank = 3
            elif name_l == q:
                match_rank = 0
            elif name_l.startswith(q):
                match_rank = 1
            elif q in name_l:
                match_rank = 2
            else:
                match_rank = 3
            is_asc_penalty = 1 if (n.ascendancy and not asc_filter and k_filter != "ascendancy") else 0
            rank = (match_rank, is_asc_penalty, kind_rank.get(n.kind, 4), name_l)
            hits.append((rank, n))

        hits.sort(key=lambda x: x[0])
        return [n for _r, n in hits[:limit]]

    def summarize_stats(
        self,
        ids,
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> list[dict]:
        """Aggregate numeric passive stats across allocated nodes."""
        totals: dict[str, dict] = {}
        for i in ids:
            n = self.nodes.get(int(i))
            if not n or n.kind == "start":
                continue
            _eff_name, eff_stats = self.resolve_node(
                n,
                class_name=class_name,
                ascendancy=ascendancy,
                node_variants=node_variants,
            )
            for raw_stat in eff_stats:
                s = str(raw_stat or "").strip()
                if not s or s.startswith("Choice: "):
                    continue
                nums = _NUM_RE.findall(s)
                if len(nums) == 1:
                    val_str = nums[0]
                    val = float(val_str)
                    has_sign = val_str.startswith(("+", "-"))
                    tpl = _NUM_RE.sub("#", s, count=1)
                    key = f"{'+' if has_sign else ''}|{tpl}"
                    entry = totals.get(key)
                    if entry is None:
                        totals[key] = {"tpl": tpl, "value": val, "count": 1, "signed": has_sign}
                    else:
                        entry["value"] += val
                        entry["count"] += 1
                else:
                    entry = totals.get(s)
                    if entry is None:
                        totals[s] = {"tpl": s, "value": None, "count": 1, "signed": False}
                    else:
                        entry["count"] += 1

        out: list[dict] = []
        for entry in totals.values():
            val = entry["value"]
            tpl = entry["tpl"]
            if val is not None:
                rounded = int(round(val)) if abs(val - round(val)) < 1e-6 else round(val, 1)
                val_txt = f"{rounded:+g}" if entry.get("signed") else f"{rounded:g}"
                text = tpl.replace("#", val_txt, 1) if "#" in tpl else tpl
                out.append({"text": text, "value": float(rounded), "count": entry["count"]})
            else:
                out.append({"text": tpl, "value": None, "count": entry["count"]})

        out.sort(key=lambda x: (0 if x["value"] is not None else 1, -x["count"], -(abs(x["value"]) if x["value"] is not None else 0), x["text"]))
        return out

    def to_canvas_payload(self) -> dict:
        kind_map = {"normal": 0, "notable": 1, "keystone": 2, "jewel": 3, "start": 4}
        visible_nodes = [n for n in self.nodes.values() if not n.hidden]
        switch_opts = {
            str(n.id): {ok: [ov["name"], ov["stats"]] for ok, ov in n.switch_options.items()}
            for n in visible_nodes
            if n.switch_options
        }
        unlock_reqs = {
            str(n.id): list(n.unlock_nodes)
            for n in visible_nodes
            if n.unlock_nodes
        }
        variant_reqs = {
            str(n.id): [n.variant_req["node_id"], n.variant_req["effect_id"]]
            for n in visible_nodes
            if n.variant_req
        }
        variant_opts = {
            str(n.id): [[o["effect_id"], o["name"], o["stats"]] for o in n.variant_options]
            for n in visible_nodes
            if n.variant_options
        }
        choice_groups = {
            str(n.id): kids
            for n in visible_nodes
            if n.is_multiple_choice and (kids := self.choice_group_children(n.id))
        }
        return {
            "version": self.version,
            "bounds": dict(self.bounds),
            "classes": list(self.classes),
            "ascendancies": list(self.ascendancies),
            "class_starts": list(self.class_starts),
            "nodes": [
                [
                    n.id,
                    round(n.x, 1),
                    round(n.y, 1),
                    kind_map.get(n.kind, 0),
                    n.name,
                    n.ascendancy,
                    list(n.stats),
                    1 if n.is_attribute else 0,
                ]
                for n in visible_nodes
            ],
            "edges": [list(e) for e in self.connectors],
            "switch_opts": switch_opts,
            "unlock_reqs": unlock_reqs,
            "variant_reqs": variant_reqs,
            "variant_opts": variant_opts,
            "choice_groups": choice_groups,
        }


_cache: dict[str, Tree] = {}


def load(version: str = "", force_refresh: bool = False, allow_network: bool = True) -> Tree | None:
    versions = [version] if version else []
    versions += [v for v in FALLBACK_VERSIONS if v not in versions]
    for ver in versions:
        if not force_refresh and ver in _cache:
            return _cache[ver]
        path = cache_dir() / f"tree_{ver}.json"
        data = None
        is_stale = True
        if path.exists():
            try:
                is_stale = (time.time() - path.stat().st_mtime) >= CACHE_TTL
                if not force_refresh and (not is_stale or not allow_network):
                    data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                log.warning("Failed to read cached tree %s: %s", path, exc)
                data = None
        if data is None and allow_network:
            try:
                r = requests.get(RAW.format(ver=ver), headers={"User-Agent": USER_AGENT}, timeout=60)
                if r.status_code == 200:
                    data = r.json()
                    atomic_write_text(path, json.dumps(data))
            except Exception as exc:
                log.warning("Failed to download passive tree %s: %s", ver, exc)
                data = None
        if data is None and path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:
                log.warning("Failed to read fallback cached tree %s: %s", path, exc)
                data = None
        if data is None:
            continue
        t = Tree(data)
        t.version = ver
        _cache[ver] = t
        return t
    return None

