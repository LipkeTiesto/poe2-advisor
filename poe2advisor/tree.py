"""Passive tree data (downloaded from the PoB2 repo and cached)."""
from __future__ import annotations

import json
import math
import re
from collections import deque
from dataclasses import dataclass, field

import requests

from .config import USER_AGENT, atomic_write_text, cache_dir

RAW = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev/src/TreeData/{ver}/tree.json"
FALLBACK_VERSIONS = ["1_0", "0_5", "0_4", "0_3"]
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


class Tree:
    def __init__(self, data: dict):
        self.version: str = ""
        self.nodes: dict[int, Node] = {}
        self.adj: dict[int, set] = {}
        self.classes: list[dict] = []
        for c in data.get("classes") or []:
            if not isinstance(c, dict):
                continue
            cname = str(c.get("name") or "").strip()
            if not cname:
                continue
            ascs = [
                str(a.get("name") or "").strip()
                for a in (c.get("ascendancies") or [])
                if isinstance(a, dict) and str(a.get("name") or "").strip()
            ]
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

        for k, v in (data.get("nodes") or {}).items():
            if not str(k).isdigit() or not isinstance(v, dict):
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
                    angle = 0.0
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
            )
            self.adj.setdefault(nid, set())
            for c in v.get("connections", []) or []:
                cid = c.get("id") if isinstance(c, dict) else c
                if cid is None:
                    continue
                cid_int = int(cid)
                self.adj[nid].add(cid_int)
                self.adj.setdefault(cid_int, set()).add(nid)
            for key in ("out", "in"):
                for cid in v.get(key, []) or []:
                    if cid is None or not str(cid).isdigit():
                        continue
                    cid_int = int(cid)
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

        # Deduplicated edges within same tree plane (avoid cross-ascendancy lines)
        edge_set: set[tuple[int, int]] = set()
        for a, nbs in self.adj.items():
            na = self.nodes.get(a)
            if not na:
                continue
            for b in nbs:
                if b <= a:
                    continue
                nb = self.nodes.get(b)
                if not nb or na.ascendancy != nb.ascendancy:
                    continue
                edge_set.add((a, b))
        self.edges: list[tuple[int, int]] = sorted(edge_set)

        main_nodes = [n for n in self.nodes.values() if not n.ascendancy]
        coord_nodes = main_nodes or list(self.nodes.values())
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
            if n.kind == "start" and n.ascendancy.lower() == al:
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
                if not node or node.ascendancy or node.kind == "start":
                    continue
                dist[nb] = d + 1
                q.append(nb)
                if node.kind in ("notable", "keystone"):
                    found.append((d + 1, node))
        found.sort(key=lambda x: x[0])
        return found[:limit]

    def shortest_path(self, allocated, target_id: int, class_name: str = "") -> list[int]:
        """Return shortest sequence of unallocated node IDs connecting tree to target_id."""
        target_id = int(target_id)
        target = self.nodes.get(target_id)
        if not target:
            return []
        alloc = {int(i) for i in (allocated or []) if int(i) in self.nodes}
        if target_id in alloc:
            return [target_id]

        t_asc = target.ascendancy
        if t_asc:
            seeds = [nid for nid in alloc if self.nodes[nid].ascendancy == t_asc]
            if not seeds:
                asc_start = self.ascendancy_start_node(t_asc)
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
                if not node or node.ascendancy != t_asc:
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

    def search(self, query: str, kind: str = "", ascendancy: str = "", limit: int = 60) -> list[Node]:
        q = str(query or "").strip().lower()
        k_filter = str(kind or "").strip().lower()
        asc_filter = str(ascendancy or "").strip().lower()
        kind_rank = {"keystone": 0, "notable": 1, "jewel": 2, "normal": 3, "start": 4}
        hits: list[tuple[tuple, Node]] = []

        for n in self.nodes.values():
            if n.kind == "start":
                continue
            if asc_filter and n.ascendancy.lower() != asc_filter:
                continue
            if k_filter:
                if k_filter == "ascendancy":
                    if not n.ascendancy:
                        continue
                elif n.kind != k_filter:
                    continue
            name_l = n.name.lower()
            stats_l = " ".join(n.stats).lower()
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

    def summarize_stats(self, ids) -> list[dict]:
        """Aggregate numeric passive stats across allocated nodes."""
        totals: dict[str, dict] = {}
        for i in ids:
            n = self.nodes.get(int(i))
            if not n or n.kind == "start":
                continue
            for raw_stat in n.stats:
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
        return {
            "version": self.version,
            "bounds": dict(self.bounds),
            "classes": list(self.classes),
            "nodes": [
                [n.id, round(n.x, 1), round(n.y, 1), kind_map.get(n.kind, 0), n.name, n.ascendancy, list(n.stats)]
                for n in self.nodes.values()
            ],
            "edges": [[a, b] for a, b in self.edges],
        }


_cache: dict[str, Tree] = {}


def load(version: str = "") -> Tree | None:
    versions = [version] if version else []
    versions += [v for v in FALLBACK_VERSIONS if v not in versions]
    for ver in versions:
        if ver in _cache:
            return _cache[ver]
        path = cache_dir() / f"tree_{ver}.json"
        data = None
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                data = None
        if data is None:
            try:
                r = requests.get(RAW.format(ver=ver), headers={"User-Agent": USER_AGENT}, timeout=60)
                if r.status_code != 200:
                    continue
                data = r.json()
                atomic_write_text(path, json.dumps(data))
            except Exception:
                continue
        t = Tree(data)
        t.version = ver
        _cache[ver] = t
        return t
    return None

