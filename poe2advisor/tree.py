"""Passive tree data (downloaded from the PoB2 repo and cached)."""
from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass

import requests

from .config import USER_AGENT, cache_dir

RAW = "https://raw.githubusercontent.com/PathOfBuildingCommunity/PathOfBuilding-PoE2/dev/src/TreeData/{ver}/tree.json"
FALLBACK_VERSIONS = ["1_0", "0_5", "0_4", "0_3"]


@dataclass
class Node:
    id: int
    name: str
    stats: list
    kind: str  # normal | notable | keystone | jewel | ascendancy | start
    ascendancy: str = ""


class Tree:
    def __init__(self, data: dict):
        self.nodes: dict[int, Node] = {}
        self.adj: dict[int, set] = {}
        for k, v in data.get("nodes", {}).items():
            if not str(k).isdigit():
                continue
            nid = int(k)
            kind = "normal"
            if v.get("isKeystone"):
                kind = "keystone"
            elif v.get("isNotable"):
                kind = "notable"
            elif v.get("isJewelSocket"):
                kind = "jewel"
            elif v.get("classStartIndex") is not None or v.get("isAscendancyStart"):
                kind = "start"
            self.nodes[nid] = Node(nid, v.get("name", ""), v.get("stats", []), kind, v.get("ascendancyName", ""))
            self.adj.setdefault(nid, set())
            for c in v.get("connections", []) or []:
                cid = c.get("id") if isinstance(c, dict) else c
                if cid is None:
                    continue
                self.adj[nid].add(int(cid))
                self.adj.setdefault(int(cid), set()).add(nid)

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


_cache: dict[str, Tree] = {}


def load(version: str) -> Tree | None:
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
                path.write_text(json.dumps(data), encoding="utf-8")
            except Exception:
                continue
        t = Tree(data)
        _cache[ver] = t
        return t
    return None
