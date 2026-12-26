"""Decode and parse Path of Building 2 export codes."""
from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET
import zlib
from dataclasses import dataclass, field

import requests

from .config import USER_AGENT
from .items import parse_pob_item


@dataclass
class Gem:
    name: str
    level: int = 0
    quality: int = 0
    enabled: bool = True
    support: bool = False


@dataclass
class SkillGroup:
    label: str = ""
    slot: str = ""
    enabled: bool = True
    gems: list = field(default_factory=list)

    @property
    def active(self) -> list:
        return [g for g in self.gems if not g.support]

    @property
    def supports(self) -> list:
        return [g for g in self.gems if g.support]


@dataclass
class Build:
    name: str = ""
    level: int = 1
    class_name: str = ""
    ascendancy: str = ""
    stats: dict = field(default_factory=dict)
    full_dps: list = field(default_factory=list)  # [(skill, dps)]
    skills: list = field(default_factory=list)
    main_group_index: int = 0
    items: dict = field(default_factory=dict)  # slot -> Item
    tree_version: str = ""
    nodes: list = field(default_factory=list)
    node_variants: dict = field(default_factory=dict)  # node_id -> effect_id
    notes: str = ""

    def stat(self, name: str, default: float = 0.0) -> float:
        try:
            return float(self.stats.get(name, default))
        except (TypeError, ValueError):
            return default

    @property
    def main_skill(self) -> SkillGroup | None:
        groups = [g for g in self.skills if g.gems]
        if 0 <= self.main_group_index - 1 < len(self.skills):
            g = self.skills[self.main_group_index - 1]
            if g.gems:
                return g
        return groups[0] if groups else None


class PobError(Exception):
    pass


def _fetch_shared(code: str) -> str:
    code = code.strip()
    m = re.match(r"https?://(?:www\.)?pobb\.in/(?:u/[^/]+/)?([\w-]+)", code)
    if m:
        url = f"https://pobb.in/{m.group(1)}/raw"
    else:
        m = re.match(r"https?://(?:www\.)?pastebin\.com/(?:raw/)?(\w+)", code)
        if not m:
            raise PobError("Unsupported link. Paste the PoB code itself or a pobb.in / pastebin link.")
        url = f"https://pastebin.com/raw/{m.group(1)}"
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
        r.raise_for_status()
    except requests.RequestException as e:
        raise PobError(f"Failed to fetch build link: {e}") from e
    return r.text.strip()


def decode(code: str) -> str:
    code = code.strip()
    if code.startswith("http"):
        code = _fetch_shared(code)
    if code.lstrip().startswith("<"):
        return code
    s = re.sub(r"\s+", "", code).replace("-", "+").replace("_", "/")
    s += "=" * (-len(s) % 4)
    try:
        return zlib.decompress(base64.b64decode(s)).decode("utf-8", errors="replace")
    except Exception as e:
        raise PobError(f"Cannot decode PoB code: {e}") from e


def _bool(v: str | None, default=True) -> bool:
    if v is None:
        return default
    return v.lower() == "true"


def _int(v, default=0) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _float(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def parse(xml_text: str) -> Build:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise PobError(f"Invalid PoB XML: {e}") from e
    b = Build()
    be = root.find("Build")
    if be is None:
        raise PobError("No <Build> element in PoB data")
    b.level = _int(be.get("level"), 1)
    b.class_name = be.get("className", "")
    b.ascendancy = be.get("ascendClassName", "")
    b.main_group_index = _int(be.get("mainSocketGroup"), 1)
    for ps in be.findall("PlayerStat"):
        b.stats[ps.get("stat")] = ps.get("value")
    for fd in be.findall("FullDPSSkill"):
        b.full_dps.append((fd.get("stat"), _float(fd.get("value"))))

    # --- skills
    se = root.find("Skills")
    if se is not None:
        sets = se.findall("SkillSet")
        container = se
        if sets:
            active = se.get("activeSkillSet")
            container = next((s for s in sets if s.get("id") == active), sets[0])
        for sk in container.findall("Skill"):
            if sk.get("removed") == "true":
                continue
            g = SkillGroup(label=sk.get("label") or "", slot=sk.get("slot") or "",
                           enabled=_bool(sk.get("enabled")))
            for ge in sk.findall("Gem"):
                sid = (ge.get("skillId") or "") + " " + (ge.get("gemId") or "")
                name = ge.get("nameSpec") or ge.get("skillId") or "?"
                g.gems.append(Gem(
                    name=name,
                    level=_int(ge.get("level")),
                    quality=_int(ge.get("quality")),
                    enabled=_bool(ge.get("enabled")),
                    support="Support" in sid,
                ))
            b.skills.append(g)

    # --- items
    ie = root.find("Items")
    if ie is not None:
        by_id = {it.get("id"): parse_pob_item("".join(it.itertext())) for it in ie.findall("Item")}
        sets = ie.findall("ItemSet")
        container = ie
        if sets:
            active = ie.get("activeItemSet")
            container = next((s for s in sets if s.get("id") == active), sets[0])
        for slot in container.findall("Slot"):
            name, iid = slot.get("name", ""), slot.get("itemId", "0")
            if iid in ("0", None) or "Abyssal" in name:
                continue
            item = by_id.get(iid)
            if item:
                key = name
                if slot.get("nodeId"):
                    key = f"Jewel {slot.get('nodeId')}"
                b.items[key] = item

    # --- tree
    te = root.find("Tree")
    if te is not None:
        specs = te.findall("Spec")
        if specs:
            idx = _int(te.get("activeSpec"), 1) - 1
            spec = specs[idx] if 0 <= idx < len(specs) else specs[0]
            b.tree_version = spec.get("treeVersion", "")
            b.nodes = [int(n) for n in (spec.get("nodes") or "").split(",") if n.strip().isdigit()]
            ov_el = spec.find("Overrides")
            if ov_el is not None:
                for vo in ov_el.findall("VariantOverride"):
                    nid_s = str(vo.get("nodeId") or "").strip()
                    eid_s = str(vo.get("effectId") or "").strip()
                    if nid_s.isdigit() and eid_s.isdigit():
                        b.node_variants[int(nid_s)] = int(eid_s)

    ne = root.find("Notes")
    if ne is not None and ne.text:
        b.notes = ne.text.strip()[:2000]
    from .tree import normalize_class_ascendancy
    b.class_name, b.ascendancy = normalize_class_ascendancy(b.class_name, b.ascendancy)
    return b


def load(code: str) -> Build:
    return parse(decode(code))
