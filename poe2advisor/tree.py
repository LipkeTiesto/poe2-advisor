"""Passive tree data (downloaded from the PoB2 repo and cached)."""
from __future__ import annotations

import json
import math
import re
import time
from collections import deque
from dataclasses import dataclass, field

import requests

from .config import USER_AGENT, atomic_write_text, cache_dir

RAW = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev/src/TreeData/{ver}/tree.json"
FALLBACK_VERSIONS = ["1_0", "0_5", "0_4", "0_3"]
CACHE_TTL = 7 * 86400  # 7 days
DEFAULT_ORBIT_RADII = [0, 82, 164, 334, 488, 657, 839, 250, 1076, 1320]
DEFAULT_SKILLS_PER_ORBIT = [1, 12, 24, 24, 72, 72, 72, 24, 72, 144]
_NUM_RE = re.compile(r"([+-]?\d+(?:\.\d+)?)")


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

            is_hidden = bool(
                v.get("unlockConstraint")
                or v.get("variantRequirement")
                or v.get("sinister")
                or v.get("isQuestReward")
            )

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

        main_nodes = [n for n in self.nodes.values() if not n.ascendancy and not n.hidden]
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

    def resolve_node(self, node: Node, class_name: str = "", ascendancy: str = "") -> tuple[str, list[str]]:
        """Return effective (name, stats) applying isSwitchable overrides for class/ascendancy."""
        opts = node.switch_options
        if opts:
            for candidate in (ascendancy, class_name):
                cand = str(candidate or "").strip().lower()
                if not cand:
                    continue
                for ok, ov in opts.items():
                    if ok.lower() == cand:
                        eff_name = ov.get("name") or node.name
                        eff_stats = ov.get("stats") if ov.get("stats") is not None else node.stats
                        return eff_name, list(eff_stats)
        return node.name, list(node.stats)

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

    def describe(self, ids) -> dict:
        out = {"keystone": [], "notable": [], "ascendancy": [], "jewel": 0, "small": 0}
        for i in ids:
            n = self.nodes.get(i)
            if not n:
                continue
            if n.ascendancy and n.kind in ("notable", "keystone"):
                out["ascendancy"].append(n)
            elif n.kind == "keystone":
                out["keystone"].append(n)
            elif n.kind == "notable":
                out["notable"].append(n)
            elif n.kind == "jewel":
                out["jewel"] += 1
            elif n.kind == "normal" and not n.ascendancy:
                out["small"] += 1
        return out

    def nearby_unallocated(self, allocated, max_dist: int = 4, limit: int = 40) -> list:
        """Notables/keystones reachable within max_dist steps from the allocated tree."""
        alloc = set(allocated)
        dist = {i: 0 for i in alloc if i in self.adj}
        q = deque(dist.keys())
        found = []
        while q:
            cur = q.popleft()
            d = dist[cur]
            if d >= max_dist:
                continue
            for nb in self.adj.get(cur, ()):
                if nb in dist:
                    continue
                node = self.nodes.get(nb)
                if not node or node.hidden or node.ascendancy or node.kind == "start":
                    continue
                dist[nb] = d + 1
                q.append(nb)
                if node.kind in ("notable", "keystone"):
                    found.append((d + 1, node))
        found.sort(key=lambda x: x[0])
        return found[:limit]

    def shortest_path(self, allocated, target_id: int, class_name: str = "", ascendancy: str = "") -> list[int]:
        """Return shortest sequence of unallocated node IDs connecting tree to target_id."""
        target_id = int(target_id)
        target = self.nodes.get(target_id)
        if not target:
            return []
        alloc = {int(i) for i in (allocated or []) if int(i) in self.nodes}
        if target_id in alloc:
            return [target_id]

        eff_asc = target.ascendancy
        if ascendancy and target.switch_options and any(k.lower() == ascendancy.strip().lower() for k in target.switch_options):
            eff_asc = ascendancy.strip()

        if eff_asc:
            seeds = [nid for nid in alloc if self._node_belongs_to_asc(self.nodes[nid], eff_asc)]
            if not seeds:
                asc_start = self.ascendancy_start_node(eff_asc)
                if asc_start is not None:
                    seeds = [asc_start]
        else:
            seeds = [nid for nid in alloc if not self.nodes[nid].ascendancy]
            if not seeds:
                cls_start = self.class_start_node(class_name)
                if cls_start is not None:
                    seeds = [cls_start]

        if not seeds:
            return [target_id]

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
                if not self._node_belongs_to_asc(node, eff_asc):
                    continue
                parent[nb] = cur
                q.append(nb)

        if not reached:
            return [target_id]

        path: list[int] = []
        cur: int | None = target_id
        while cur is not None:
            node = self.nodes.get(cur)
            if cur not in alloc and (not node or node.kind != "start"):
                path.append(cur)
            cur = parent.get(cur)
        path.reverse()
        return path or [target_id]

    def search(self, query: str, kind: str = "", ascendancy: str = "", limit: int = 60, class_name: str = "") -> list[Node]:
        q = str(query or "").strip().lower()
        k_filter = str(kind or "").strip().lower()
        asc_filter = str(ascendancy or "").strip().lower()
        kind_rank = {"keystone": 0, "notable": 1, "jewel": 2, "normal": 3, "start": 4}
        hits: list[tuple[tuple, Node]] = []

        for n in self.nodes.values():
            if n.kind == "start" or n.hidden:
                continue
            if asc_filter and not self._node_belongs_to_asc(n, asc_filter):
                continue
            if k_filter:
                if k_filter == "ascendancy":
                    if not n.ascendancy:
                        continue
                elif n.kind != k_filter:
                    continue
            eff_name, eff_stats = self.resolve_node(n, class_name=class_name, ascendancy=ascendancy)
            name_l = eff_name.lower()
            stats_l = " ".join(eff_stats).lower()
            if q and q not in name_l and q not in stats_l:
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

    def summarize_stats(self, ids, class_name: str = "", ascendancy: str = "") -> list[dict]:
        """Aggregate numeric passive stats across allocated nodes."""
        totals: dict[str, dict] = {}
        for i in ids:
            n = self.nodes.get(int(i))
            if not n or n.kind == "start":
                continue
            _eff_name, eff_stats = self.resolve_node(n, class_name=class_name, ascendancy=ascendancy)
            for raw_stat in eff_stats:
                s = str(raw_stat or "").strip()
                if not s:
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
        }


_cache: dict[str, Tree] = {}


def load(version: str = "", force_refresh: bool = False) -> Tree | None:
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
                if not force_refresh and not is_stale:
                    data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                data = None
        if data is None:
            try:
                r = requests.get(RAW.format(ver=ver), headers={"User-Agent": USER_AGENT}, timeout=60)
                if r.status_code == 200:
                    data = r.json()
                    atomic_write_text(path, json.dumps(data))
            except Exception:
                data = None
        if data is None and path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                data = None
        if data is None:
            continue
        t = Tree(data)
        t.version = ver
        _cache[ver] = t
        return t
    return None

