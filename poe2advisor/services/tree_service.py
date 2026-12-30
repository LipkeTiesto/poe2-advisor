"""Interactive Passive Skill Tree and AI passive route service."""
from __future__ import annotations

from .. import manual
from .. import tree as tree_mod


class TreeServiceMixin:
    def _serialize_tree_summary(
        self,
        t,
        nodes: list[int],
        class_name: str = "",
        ascendancy: str = "",
        node_variants: dict | None = None,
    ) -> dict:
        clean_nodes = [int(n) for n in (nodes or []) if str(n).isdigit()]
        nv = node_variants or {}
        ti = t.describe(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)
        nearby = t.nearby_unallocated(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)
        stats_summary = t.summarize_stats(clean_nodes, class_name=class_name, ascendancy=ascendancy, node_variants=nv)[:40]

        def _fmt_node(n):
            return {"id": n.id, "name": n.name, "stats": list(n.stats)}

        def _fmt_nearby(d, n):
            return {"id": n.id, "dist": d, "name": n.name, "stats": list(n.stats)}

        return {
            "allocated": len(clean_nodes),
            "small": ti["small"],
            "ascendancy_small": int(ti.get("ascendancy_small") or 0),
            "jewels": ti["jewel"],
            "keystones": [_fmt_node(n) for n in ti["keystone"]],
            "ascendancy": [_fmt_node(n) for n in ti["ascendancy"]],
            "notables": [_fmt_node(n) for n in ti["notable"]],
            "nearby": [_fmt_nearby(d, n) for d, n in nearby[:24]],
            "stats_summary": stats_summary,
        }

    def _active_tree_version(self, version: str = "") -> str:
        if version:
            return str(version)
        if self._build and self._build.tree_version:
            return self._build.tree_version
        if self._manual.tree_version:
            return self._manual.tree_version
        return "1_0"

    def _active_tree_state(self, t=None) -> tuple[list[int], dict[int, int], str, str]:
        if self._source in ("pob", "oauth") and self._build is not None:
            nodes = [int(x) for x in (self._build.nodes or []) if str(x).isdigit()]
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._build, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            }
            raw_cls = self._build.class_name
            raw_asc = self._build.ascendancy
        else:
            nodes = [int(x) for x in (self._manual.nodes or []) if str(x).isdigit()]
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._manual, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit()
            }
            raw_cls = self._manual.class_name
            raw_asc = self._manual.ascendancy
        cls_name, asc_name = tree_mod.normalize_class_ascendancy(raw_cls, raw_asc, tree=t, nodes=nodes)
        return nodes, variants, cls_name, asc_name

    def _resolve_ai_passives(self, t=None) -> list[dict]:
        with self._lock:
            specs = list(self._ai_passive_specs or [])
        if not specs:
            return []
        if t is None:
            t = tree_mod.load(self._active_tree_version())
        if t is None:
            return []
        nodes, variants, cls_name, asc_name = self._active_tree_state(t)
        return t.plan_recommendations(
            specs,
            nodes,
            class_name=cls_name,
            ascendancy=asc_name,
            node_variants=variants,
        )

    def clear_ai_passives(self) -> dict:
        with self._lock:
            self._ai_passive_specs = []
            self._save_chat_locked()
        return {"ok": True, "ai_passives": []}

    def get_passive_tree(self, version: str = "") -> dict:
        ver = self._active_tree_version(version)
        t = tree_mod.load(ver)
        if t is None:
            msg = (
                "Не вдалося завантажити дані пасивного дерева."
                if self._s.language == "uk"
                else "Failed to load passive skill tree data."
            )
            return {"ok": False, "error": msg}
        t_ver = t.version or ver
        payload = self._tree_payload_cache.get(t_ver)
        if payload is None:
            payload = t.to_canvas_payload()
            self._tree_payload_cache[t_ver] = payload
        nodes, variants, class_name, ascendancy = self._active_tree_state(t)
        summary = self._serialize_tree_summary(
            t,
            nodes,
            class_name=class_name,
            ascendancy=ascendancy,
            node_variants=variants,
        )
        return {
            "ok": True,
            "tree": payload,
            "allocated": nodes,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "source": self._source,
            "class_name": class_name,
            "ascendancy": ascendancy,
            "summary": summary,
            "ai_passives": self._resolve_ai_passives(t),
        }

    def toggle_passive_node(self, node_id: int, auto_path: bool = False) -> dict:
        try:
            nid = int(node_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": "Invalid node ID"}
        ver = self._active_tree_version()
        t = tree_mod.load(ver)
        if t is None:
            return {"ok": False, "error": "Passive tree data unavailable"}
        if nid not in t.nodes:
            return {"ok": False, "error": "Node not found"}

        cur, variants, cls_name, asc_name = self._active_tree_state(t)

        cur_set = set(cur)
        if nid in cur_set:
            drop_ids = {nid}
            drop_ids.update(t.choice_group_children(nid))
            updated = [x for x in cur if x not in drop_ids]
            for did in drop_ids:
                variants.pop(did, None)
            # Drop child variantRequirement nodes that depended on the removed parent node
            updated = [
                x for x in updated
                if not ((tn := t.nodes.get(x)) and tn.variant_req and tn.variant_req["node_id"] in drop_ids)
            ]
        else:
            target_node = t.nodes.get(nid)
            if target_node and target_node.ascendancy and not asc_name:
                cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, target_node.ascendancy, tree=t)
            if auto_path:
                path = t.shortest_path(cur, nid, class_name=cls_name, ascendancy=asc_name, node_variants=variants)
                add_ids = path or [nid]
            else:
                add_ids = [nid]
            updated = list(cur)
            for aid in add_ids:
                tn = t.nodes.get(aid)
                if tn and tn.is_multiple_choice_option:
                    sibs = set(t.choice_group_siblings(aid))
                    if sibs:
                        updated = [x for x in updated if x not in sibs]
                        cur_set -= sibs
                        for sid in sibs:
                            variants.pop(sid, None)
                if aid not in cur_set:
                    updated.append(aid)
                    cur_set.add(aid)
                if tn and tn.variant_options and aid not in variants:
                    variants[aid] = tn.variant_options[0]["effect_id"]
                if tn and tn.ascendancy and not asc_name:
                    cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, tn.ascendancy, tree=t)

        if self._source in ("pob", "oauth") and self._build is not None:
            self._build.nodes = updated
            self._build.node_variants = variants
            self._build.class_name = cls_name
            self._build.ascendancy = asc_name
            if not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            self._manual.nodes = updated
            self._manual.node_variants = variants
            self._manual.class_name = cls_name
            self._manual.ascendancy = asc_name
            self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": updated,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, updated, class_name=cls_name, ascendancy=asc_name, node_variants=variants),
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }

    def set_passive_variant(self, node_id: int, effect_id: int, auto_path: bool = True) -> dict:
        try:
            nid = int(node_id)
            eid = int(effect_id)
        except (TypeError, ValueError):
            return {"ok": False, "error": "Invalid node or variant ID"}
        ver = self._active_tree_version()
        t = tree_mod.load(ver)
        if t is None:
            return {"ok": False, "error": "Passive tree data unavailable"}
        tn = t.nodes.get(nid)
        if tn is None:
            return {"ok": False, "error": "Node not found"}
        valid_eids = {int(o["effect_id"]) for o in (tn.variant_options or [])}
        if eid not in valid_eids:
            return {"ok": False, "error": "Invalid variant option"}

        cur, variants, cls_name, asc_name = self._active_tree_state(t)

        if tn.ascendancy and (not asc_name or not t._node_belongs_to_asc(tn, asc_name)):
            cls_name, asc_name = tree_mod.normalize_class_ascendancy(cls_name, tn.ascendancy, tree=t)

        updated = list(cur)
        if nid not in set(updated):
            add_ids = (
                t.shortest_path(updated, nid, class_name=cls_name, ascendancy=asc_name, node_variants=variants)
                if auto_path
                else [nid]
            )
            for aid in (add_ids or [nid]):
                if aid not in updated:
                    updated.append(aid)

        variants[nid] = eid
        # Remove allocated variantRequirement children belonging to a different option of this node
        updated = [
            x for x in updated
            if not (
                (cn := t.nodes.get(x))
                and cn.variant_req
                and cn.variant_req["node_id"] == nid
                and cn.variant_req["effect_id"] != eid
            )
        ]

        if self._source in ("pob", "oauth") and self._build is not None:
            self._build.nodes = updated
            self._build.node_variants = variants
            self._build.class_name = cls_name
            self._build.ascendancy = asc_name
            if not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            self._manual.nodes = updated
            self._manual.node_variants = variants
            self._manual.class_name = cls_name
            self._manual.ascendancy = asc_name
            self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": updated,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, updated, class_name=cls_name, ascendancy=asc_name, node_variants=variants),
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }

    def set_passive_nodes(
        self,
        node_ids: list,
        class_name: str | None = None,
        ascendancy: str | None = None,
    ) -> dict:
        seen: set[int] = set()
        clean: list[int] = []
        for raw in node_ids or []:
            if str(raw).isdigit():
                nid = int(raw)
                if nid not in seen:
                    seen.add(nid)
                    clean.append(nid)
        ver = self._active_tree_version()
        t = tree_mod.load(ver)

        if self._source in ("pob", "oauth") and self._build is not None:
            raw_cls = str(class_name).strip() if class_name is not None else self._build.class_name
            raw_asc = str(ascendancy).strip() if ascendancy is not None else self._build.ascendancy
            eff_cls, eff_asc = tree_mod.normalize_class_ascendancy(
                raw_cls, raw_asc, tree=t, nodes=None if ascendancy is not None else clean
            )
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._build, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit() and int(k) in seen
            }
            self._build.nodes = clean
            self._build.node_variants = variants
            self._build.class_name = eff_cls
            self._build.ascendancy = eff_asc
            if t is not None and not self._build.tree_version:
                self._build.tree_version = t.version or ver
            a_dict = self._set_active_build(self._build, self._source, pob_code=self._active_pob_code)
        else:
            raw_cls = str(class_name).strip() if class_name is not None else self._manual.class_name
            raw_asc = str(ascendancy).strip() if ascendancy is not None else self._manual.ascendancy
            eff_cls, eff_asc = tree_mod.normalize_class_ascendancy(
                raw_cls, raw_asc, tree=t, nodes=None if ascendancy is not None else clean
            )
            variants = {
                int(k): int(v)
                for k, v in (getattr(self._manual, "node_variants", None) or {}).items()
                if str(k).isdigit() and str(v).isdigit() and int(k) in seen
            }
            self._manual.nodes = clean
            self._manual.node_variants = variants
            self._manual.class_name = eff_cls
            self._manual.ascendancy = eff_asc
            if t is not None:
                self._manual.tree_version = t.version or ver
            self._save_manual()
            a_dict = self._set_active_build(manual.to_build(self._manual), "manual")

        return {
            "ok": True,
            "allocated": clean,
            "node_variants": {str(k): int(v) for k, v in variants.items()},
            "summary": self._serialize_tree_summary(t, clean, class_name=eff_cls, ascendancy=eff_asc, node_variants=variants) if t else None,
            "ai_passives": self._resolve_ai_passives(t),
            "analysis": a_dict,
            "manual": self._serialize_manual(),
            "profiles": self._serialize_profiles(),
        }
