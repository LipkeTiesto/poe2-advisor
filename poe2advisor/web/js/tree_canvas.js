// Passive Skill Tree graph indexing, coordinate/variant resolution, BFS hover path, and HTML5 canvas renderer.
import { TREE_KIND_NAME, hooks, state, treeView } from "./state.js";
import { fill, tr } from "./i18n.js";
import { $, api, esc, switchView, toast } from "./api.js";

export function getAllocatedIds() {
  const raw = state.analysis?.nodes || state.manual?.nodes || [];
  return raw.map((x) => Number(x)).filter((n) => Number.isFinite(n));
}

export function getAllocatedSet() {
  return new Set(getAllocatedIds());
}

export function activeNodeVariants() {
  return state.analysis?.node_variants || state.manual?.node_variants || {};
}

export function resolveActiveClassAsc() {
  const placeholders = new Set(["", "exile", "none", "unknown", "-", "—"]);
  const clean = (v) => {
    const s = String(v || "").trim();
    return placeholders.has(s.toLowerCase()) ? "" : s;
  };
  const stCls = clean(state.analysis?.class_name) || clean(state.manual?.class_name);
  const stAsc = clean(state.analysis?.ascendancy) || clean(state.manual?.ascendancy);
  let rawCls = stCls;
  let rawAsc = stAsc;
  if (!rawCls && !rawAsc) {
    rawCls = clean($("tree-class")?.value);
    rawAsc = clean($("tree-ascendancy")?.value);
  }

  const ascByLower = new Map();
  for (const a of treeView.ascMeta || []) {
    if (a?.name) ascByLower.set(a.name.toLowerCase(), a);
  }
  const clsByLower = new Map();
  for (const c of Object.keys(treeView.ascByClass || {})) {
    clsByLower.set(c.toLowerCase(), c);
  }

  let cls = rawCls;
  let asc = rawAsc;
  let cl = cls.toLowerCase();
  let al = asc.toLowerCase();

  if (al && clsByLower.has(al) && !ascByLower.has(al)) {
    if (!cl || cl === al) cls = clsByLower.get(al);
    asc = "";
    al = "";
    cl = cls.toLowerCase();
  }
  if (cl && ascByLower.has(cl)) {
    const metaCls = ascByLower.get(cl);
    if (al && ascByLower.has(al) && al !== cl) {
      const metaAsc = ascByLower.get(al);
      asc = metaAsc.name;
      cls = metaAsc.class_name || "";
    } else {
      asc = metaCls.name;
      cls = metaCls.class_name || "";
    }
  } else if (al && ascByLower.has(al)) {
    const metaAsc = ascByLower.get(al);
    asc = metaAsc.name;
    if (metaAsc.class_name) cls = metaAsc.class_name;
  } else if (cl && clsByLower.has(cl)) {
    cls = clsByLower.get(cl);
  }

  return { cls, asc };
}

export function activeTreeClass() {
  return resolveActiveClassAsc().cls;
}

export function activeTreeAsc() {
  return resolveActiveClassAsc().asc;
}

export function formatVariantLabel(opt, allOpts) {
  const name = String(opt?.name || "").trim();
  if (!Array.isArray(allOpts) || allOpts.length <= 1) return name;
  const dupCount = allOpts.filter((o) => String(o?.name || "").trim() === name).length;
  if (dupCount <= 1) return name;
  const optStats = (opt?.stats || []).map((s) => String(s || "").trim()).filter(Boolean);
  const otherSets = allOpts
    .filter((o) => o !== opt)
    .map((o) => new Set((o?.stats || []).map((s) => String(s || "").trim()).filter(Boolean)));
  const uniqueStats = optStats.filter((st) => !otherSets.every((set) => set.has(st)));
  for (const st of uniqueStats) {
    if (st.startsWith("Grants Skill:")) {
      const skill = st.slice("Grants Skill:".length).trim();
      if (skill) return name ? `${name} — ${skill}` : skill;
    }
  }
  if (uniqueStats.length) {
    return name ? `${name} — ${uniqueStats[0]}` : uniqueStats[0];
  }
  return name;
}

export function nodeHasChoices(n) {
  if (!n) return false;
  const nid = String(n.id);
  return (treeView.variantOpts[nid] || []).length > 0 || (treeView.choiceGroups[nid] || []).length > 0;
}

export function effectiveAscName(n) {
  if (!n || !n.asc) return "";
  const curAsc = activeTreeAsc();
  if (curAsc && nodeBelongsToAsc(n, curAsc)) return curAsc;
  return n.asc;
}

export function resolveTreeNode(n) {
  if (!n) return { name: "", stats: [], variantOptions: [], selectedEffectId: null };
  let effName = n.name;
  let effStats = Array.isArray(n.stats) ? [...n.stats] : [];
  const opts = treeView.switchOpts[String(n.id)];
  if (opts) {
    const cands = [activeTreeAsc(), activeTreeClass()];
    let matched = false;
    for (const c of cands) {
      if (!c) continue;
      const cl = c.toLowerCase();
      for (const [ok, ov] of Object.entries(opts)) {
        if (ok.toLowerCase() === cl && Array.isArray(ov)) {
          effName = ov[0] || n.name;
          effStats = Array.isArray(ov[1]) ? [...ov[1]] : [...n.stats];
          matched = true;
          break;
        }
      }
      if (matched) break;
    }
  }
  const rawVars = treeView.variantOpts[String(n.id)] || [];
  const baseOpts = rawVars.map((v) => ({
    effectId: Number(v[0]),
    name: String(v[1] || ""),
    stats: Array.isArray(v[2]) ? v[2] : [],
  }));
  const variantOptions = baseOpts.map((o) => ({
    ...o,
    label: formatVariantLabel(o, baseOpts),
  }));
  const varMap = activeNodeVariants();
  const rawSel = varMap[String(n.id)];
  const selectedEffectId = rawSel !== undefined && rawSel !== null && Number.isFinite(Number(rawSel))
    ? Number(rawSel)
    : null;
  if (variantOptions.length) {
    if (selectedEffectId !== null) {
      const chosen = variantOptions.find((o) => o.effectId === selectedEffectId);
      if (chosen) {
        effName = chosen.label || chosen.name || effName;
        const merged = [];
        for (const st of effStats) {
          const sl = String(st || "").trim();
          if (!sl || sl.startsWith("Select ") || sl.startsWith("Enables a set of passives")) continue;
          if (!merged.includes(sl)) merged.push(sl);
        }
        for (const st of chosen.stats) {
          const sl = String(st || "").trim();
          if (sl && !merged.includes(sl)) merged.push(sl);
        }
        effStats = merged;
      }
    } else if (!effStats.length) {
      const names = variantOptions.map((o) => o.label || o.name).filter(Boolean);
      if (names.length) effStats = [`${tr("tree_variant_pick")} ${names.join(" / ")}`];
    }
  }
  return { name: effName, stats: effStats, variantOptions, selectedEffectId };
}

export function isAscHidden(ascName) {
  if (!ascName) return false;
  const meta = treeView.ascMetaMap.get(ascName);
  if (!meta) return false;
  const curAsc = activeTreeAsc();
  if (meta.replace && curAsc !== ascName) return true;
  if (meta.replace_by && curAsc === meta.replace_by) return true;
  return false;
}

export function nodeBelongsToAsc(n, ascName) {
  const al = String(ascName || "").trim().toLowerCase();
  if (!al) return !n.asc;
  if (n.asc && n.asc.toLowerCase() === al) return true;
  const opts = treeView.switchOpts[String(n.id)];
  if (opts) {
    return Object.keys(opts).some((k) => k.toLowerCase() === al);
  }
  return false;
}

export function isNodeUnlocked(n, alloc, hoverId) {
  if (!n) return false;
  const reqs = treeView.unlockReqs[String(n.id)];
  if (!reqs || !reqs.length) return true;
  if (alloc.has(n.id)) return true;
  if (hoverId === 5571 && reqs.includes(5571)) return true;
  return reqs.every((rid) => alloc.has(Number(rid)));
}

export function isVariantNodeVisible(n, alloc, variants) {
  if (!n) return false;
  const vr = treeView.variantReqs[String(n.id)];
  if (!vr) return true;
  const pid = Number(vr[0]);
  const reqEff = vr[1] === null || vr[1] === undefined ? null : Number(vr[1]);
  const rawSel = alloc.has(pid) ? variants[String(pid)] : undefined;
  const selEff = rawSel !== undefined && rawSel !== null && Number.isFinite(Number(rawSel)) ? Number(rawSel) : null;
  if (reqEff === null) return selEff === null;
  return selEff === reqEff || alloc.has(n.id);
}

export function isNodeVisibleOnCanvas(n, alloc, curAsc, variants, hoverId) {
  if (!n) return false;
  if (n.kind === "start" && !n.asc) return false;
  if (n.asc) {
    if (!curAsc || !nodeBelongsToAsc(n, curAsc)) return false;
  }
  if (!isNodeUnlocked(n, alloc, hoverId)) return false;
  if (!isVariantNodeVisible(n, alloc, variants)) return false;
  return true;
}

export function getAscRenderMeta(curAsc, fallbackAsc) {
  if (curAsc && treeView.ascMetaMap.has(curAsc)) return treeView.ascMetaMap.get(curAsc);
  if (fallbackAsc && treeView.ascMetaMap.has(fallbackAsc)) return treeView.ascMetaMap.get(fallbackAsc);
  return null;
}

export function getNodeRenderPos(n, curAsc = activeTreeAsc()) {
  if (n && n.asc && curAsc && nodeBelongsToAsc(n, curAsc)) {
    const meta = getAscRenderMeta(curAsc, n.asc);
    if (meta && Number.isFinite(meta.x) && Number.isFinite(meta.y)) {
      return { x: n.x - meta.x, y: n.y - meta.y };
    }
  }
  return { x: n.x, y: n.y };
}

export function getEdgeRenderOffset(na, nb, curAsc) {
  if (curAsc && (nodeBelongsToAsc(na, curAsc) || nodeBelongsToAsc(nb, curAsc))) {
    const meta = getAscRenderMeta(curAsc, na.asc || nb.asc);
    if (meta && Number.isFinite(meta.x) && Number.isFinite(meta.y)) {
      return { dx: -meta.x, dy: -meta.y };
    }
  }
  return { dx: 0, dy: 0 };
}

export function edgeKey(a, b) {
  return a < b ? `${a}:${b}` : `${b}:${a}`;
}

export function updateTreeNavPill() {
  const pill = $("nav-tree-pill");
  if (!pill) return;
  const count = getAllocatedSet().size;
  pill.textContent = count > 0 ? `(${count})` : "";
  pill.hidden = count === 0;
}

export function indexTreePayload(payload) {
  treeView.nodeMap = new Map();
  treeView.nodeList = [];
  treeView.adj = new Map();
  treeView.switchOpts = payload?.switch_opts || {};
  treeView.unlockReqs = payload?.unlock_reqs || {};
  treeView.variantReqs = payload?.variant_reqs || {};
  treeView.variantOpts = payload?.variant_opts || {};
  treeView.choiceGroups = payload?.choice_groups || {};
  treeView.ascMeta = Array.isArray(payload?.ascendancies) ? payload.ascendancies : [];
  treeView.ascMetaMap = new Map(treeView.ascMeta.map((a) => [a.name, a]));
  treeView.classStarts = Array.isArray(payload?.class_starts) ? payload.class_starts : [];
  const ascByClass = {};
  for (const cls of payload?.classes || []) {
    const cname = cls?.name || "";
    if (!cname) continue;
    ascByClass[cname] = (cls.ascendancies || []).map((a) => (typeof a === "string" ? a : a?.name)).filter(Boolean);
  }
  treeView.ascByClass = ascByClass;

  for (const row of payload?.nodes || []) {
    const [id, x, y, kIdx, name, asc, stats, isAttr] = row;
    const nid = Number(id);
    const node = {
      id: nid,
      x: Number(x),
      y: Number(y),
      kind: TREE_KIND_NAME[kIdx] || "normal",
      name: String(name || ""),
      asc: String(asc || ""),
      stats: Array.isArray(stats) ? stats : [],
      isAttr: Boolean(isAttr),
    };
    treeView.nodeMap.set(nid, node);
    treeView.nodeList.push(node);
    treeView.adj.set(nid, []);
  }
  for (const e of payload?.edges || []) {
    const a = Number(e[0]);
    const b = Number(e[1]);
    if (treeView.adj.has(a) && treeView.adj.has(b)) {
      treeView.adj.get(a).push(b);
      treeView.adj.get(b).push(a);
    }
  }
  for (const cs of treeView.classStarts) {
    const hubId = Number(cs.id);
    if (!treeView.adj.has(hubId)) treeView.adj.set(hubId, []);
    for (const lid of cs.linked || []) {
      const lNum = Number(lid);
      if (!treeView.adj.has(lNum)) continue;
      treeView.adj.get(hubId).push(lNum);
      treeView.adj.get(lNum).push(hubId);
    }
  }
  populateTreeClassSelects();
}

export function populateTreeClassSelects() {
  const clsSel = $("tree-class");
  const ascSel = $("tree-ascendancy");
  if (!clsSel || !ascSel) return;
  const { cls: activeCls, asc: activeAsc } = resolveActiveClassAsc();
  const classes = Object.keys(treeView.ascByClass);
  if (!classes.length) {
    clsSel.innerHTML = `<option value="">${esc(tr("tree_class_any"))}</option>`;
    ascSel.innerHTML = `<option value="">${esc(tr("tree_asc_any"))}</option>`;
    return;
  }
  const clsOpts = [`<option value="">${esc(tr("tree_class_any"))}</option>`];
  for (const cn of classes) {
    clsOpts.push(`<option value="${esc(cn)}">${esc(cn)}</option>`);
  }
  clsSel.innerHTML = clsOpts.join("");
  const matchedCls = classes.find((c) => c.toLowerCase() === activeCls.toLowerCase()) || "";
  clsSel.value = matchedCls;

  const chosenCls = matchedCls || activeCls;
  let ascList = chosenCls && treeView.ascByClass[chosenCls] ? treeView.ascByClass[chosenCls] : [];
  if (!ascList.length) {
    ascList = Array.from(new Set(Object.values(treeView.ascByClass).flat()));
  }
  const ascOpts = [`<option value="">${esc(tr("tree_asc_any"))}</option>`];
  for (const an of ascList) {
    ascOpts.push(`<option value="${esc(an)}">${esc(an)}</option>`);
  }
  ascSel.innerHTML = ascOpts.join("");
  const matchedAsc = ascList.find((a) => a.toLowerCase() === activeAsc.toLowerCase()) || "";
  ascSel.value = matchedAsc;
}

export function setTreeOverlay(msg) {
  const ov = $("tree-status-overlay");
  if (!ov) return;
  if (!msg) {
    ov.hidden = true;
    ov.textContent = "";
  } else {
    ov.hidden = false;
    ov.textContent = msg;
  }
}

export async function ensureTreeLoaded(force = false) {
  const targetVer = state.analysis?.tree_version || state.manual?.tree_version || "";
  if (state.treeLoading) return;
  if (!force && state.treeData && (!targetVer || state.treeData.version === targetVer)) {
    if ($("view-passives")?.classList.contains("active")) hooks.renderPassives();
    if ($("view-ai")?.classList.contains("active")) hooks.renderAiPassivePlan();
    return;
  }
  state.treeLoading = true;
  state.treeError = "";
  setTreeOverlay(tr("tree_loading"));
  try {
    const res = await api().get_passive_tree("");
    if (!res?.ok || !res.tree) {
      state.treeError = res?.error || tr("tree_err_load");
      setTreeOverlay(state.treeError);
      return;
    }
    state.treeData = res.tree;
    state.treeSummary = res.summary || null;
    if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
    if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
    if (res.class_name && state.manual && !state.manual.class_name) state.manual.class_name = res.class_name;
    if (res.ascendancy && state.manual && !state.manual.ascendancy) state.manual.ascendancy = res.ascendancy;
    indexTreePayload(res.tree);
    setTreeOverlay("");
    if ($("view-passives")?.classList.contains("active")) {
      hooks.renderPassives();
      resizeTreeCanvas();
      if (!treeView.fitted) {
        const curAsc = activeTreeAsc();
        if (curAsc) fitCenterAscendancy();
        else fitTreeView();
        treeView.fitted = true;
        treeView.lastSyncedAsc = curAsc;
        treeView.lastSyncedCls = activeTreeClass();
      }
      drawTreeCanvas();
    }
    if ($("view-ai")?.classList.contains("active")) {
      hooks.renderAiPassivePlan();
    }
  } catch (e) {
    state.treeError = String(e || tr("tree_err_load"));
    setTreeOverlay(state.treeError);
  } finally {
    state.treeLoading = false;
  }
}

export function resizeTreeCanvas() {
  const canvas = $("tree-canvas");
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  if (rect.width < 10 || rect.height < 10) return;
  const dpr = Math.max(1, Math.min(2, window.devicePixelRatio || 1));
  const w = Math.round(rect.width * dpr);
  const h = Math.round(rect.height * dpr);
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  const ctx = canvas.getContext("2d");
  if (ctx) ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

export function fitCenterAscendancy() {
  const canvas = $("tree-canvas");
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  const cw = Math.max(100, rect.width || 720);
  const ch = Math.max(100, rect.height || 580);
  const scale = Math.max(0.010, Math.min(0.45, (Math.min(cw, ch) * 0.78) / 3300));
  treeView.scale = scale;
  treeView.tx = cw / 2;
  treeView.ty = ch / 2;
  drawTreeCanvas();
}

export function fitTreeView() {
  const canvas = $("tree-canvas");
  if (!canvas || !state.treeData) return;
  const rect = canvas.getBoundingClientRect();
  const cw = Math.max(100, rect.width);
  const ch = Math.max(100, rect.height);
  const alloc = getAllocatedSet();
  const curAsc = activeTreeAsc();
  const variants = activeNodeVariants();
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  const useAlloc = alloc.size > 0;
  if (useAlloc) {
    for (const id of alloc) {
      const n = treeView.nodeMap.get(id);
      if (!n) continue;
      if (n.asc && (!curAsc || !nodeBelongsToAsc(n, curAsc))) continue;
      const p = getNodeRenderPos(n, curAsc);
      if (p.x < minX) minX = p.x;
      if (p.x > maxX) maxX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.y > maxY) maxY = p.y;
    }
    if (alloc.size < 4) {
      const hub = findActiveClassStart();
      if (hub) {
        minX = Math.min(minX, hub.x);
        maxX = Math.max(maxX, hub.x);
        minY = Math.min(minY, hub.y);
        maxY = Math.max(maxY, hub.y);
      }
    }
  } else if (curAsc) {
    fitCenterAscendancy();
    return;
  } else {
    for (const n of treeView.nodeList) {
      if (n.asc) continue;
      if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, null)) continue;
      if (n.x < minX) minX = n.x;
      if (n.x > maxX) maxX = n.x;
      if (n.y < minY) minY = n.y;
      if (n.y > maxY) maxY = n.y;
    }
  }
  if (!Number.isFinite(minX)) {
    const b = state.treeData.bounds || {};
    minX = b.min_x ?? -12000;
    maxX = b.max_x ?? 12000;
    minY = b.min_y ?? -12000;
    maxY = b.max_y ?? 12000;
  }
  const spanX = Math.max(400, maxX - minX);
  const spanY = Math.max(400, maxY - minY);
  const pad = useAlloc ? 0.65 : 0.88;
  let scale = Math.min((cw * pad) / spanX, (ch * pad) / spanY);
  scale = Math.max(0.010, Math.min(useAlloc ? 0.24 : 0.90, scale));
  treeView.scale = scale;
  treeView.tx = cw / 2 - ((minX + maxX) / 2) * scale;
  treeView.ty = ch / 2 - ((minY + maxY) / 2) * scale;
  drawTreeCanvas();
}

export function findActiveClassStart() {
  const cls = activeTreeClass().toLowerCase();
  if (!cls) return null;
  return treeView.classStarts.find((cs) => (cs.classes || []).some((c) => c.toLowerCase() === cls)) || null;
}

export function panToCoords(x, y, targetScale) {
  const canvas = $("tree-canvas");
  if (!canvas) return;
  const rect = canvas.getBoundingClientRect();
  treeView.scale = Math.max(0.010, Math.min(0.90, targetScale));
  treeView.tx = rect.width / 2 - x * treeView.scale;
  treeView.ty = rect.height / 2 - y * treeView.scale;
  drawTreeCanvas();
}

export function focusTreeNode(nodeId) {
  const node = treeView.nodeMap.get(Number(nodeId));
  const canvas = $("tree-canvas");
  if (!node || !canvas) return;
  const curAsc = activeTreeAsc();
  if (node.asc && (!curAsc || !nodeBelongsToAsc(node, curAsc))) {
    const targetAsc = node.asc;
    const meta = treeView.ascMetaMap.get(targetAsc);
    const targetCls = activeTreeClass() || meta?.class_name || "";
    setPassiveNodes(getAllocatedIds(), targetCls, targetAsc).then(() => {
      treeView.hoverId = node.id;
      updateHoverPath(node);
      const p = getNodeRenderPos(node, targetAsc);
      panToCoords(p.x, p.y, Math.max(treeView.scale, 0.16));
    });
    return;
  }
  treeView.hoverId = node.id;
  updateHoverPath(node);
  const p = getNodeRenderPos(node, curAsc);
  panToCoords(p.x, p.y, Math.max(treeView.scale, 0.20));
}

export function computeHoverPath(target) {
  const nodeSet = new Set();
  const edgeKeys = new Set();
  if (!target || !state.treeAutoPath) return { nodeSet, edgeKeys };
  const alloc = getAllocatedSet();
  if (alloc.has(target.id) || target.kind === "start") return { nodeSet, edgeKeys };
  const variants = activeNodeVariants();

  let effAsc = target.asc;
  const curAsc = activeTreeAsc();
  if (curAsc && treeView.switchOpts[String(target.id)] && Object.keys(treeView.switchOpts[String(target.id)]).some((k) => k.toLowerCase() === curAsc.toLowerCase())) {
    effAsc = curAsc;
  }

  let seeds = [];
  if (effAsc) {
    for (const id of alloc) {
      const n = treeView.nodeMap.get(id);
      if (n && nodeBelongsToAsc(n, effAsc)) seeds.push(id);
    }
    const start = treeView.nodeList.find((n) => n.kind === "start" && nodeBelongsToAsc(n, effAsc));
    if (start && !seeds.includes(start.id)) seeds.push(start.id);
  } else {
    for (const id of alloc) {
      const n = treeView.nodeMap.get(id);
      if (n && !n.asc) seeds.push(id);
    }
    const hub = findActiveClassStart();
    if (hub && !seeds.includes(Number(hub.id))) seeds.push(Number(hub.id));
  }
  if (!seeds.length) return { nodeSet, edgeKeys };

  const parent = new Map(seeds.map((s) => [s, null]));
  const q = [...seeds];
  let head = 0;
  let found = false;
  while (head < q.length) {
    const cur = q[head++];
    if (cur === target.id) { found = true; break; }
    for (const nb of treeView.adj.get(cur) || []) {
      if (parent.has(nb)) continue;
      const nn = treeView.nodeMap.get(nb);
      if (!nn || !nodeBelongsToAsc(nn, effAsc)) continue;
      if (!isNodeUnlocked(nn, alloc, null) && !alloc.has(nb)) continue;
      if (!isVariantNodeVisible(nn, alloc, variants) && !alloc.has(nb)) continue;
      parent.set(nb, cur);
      q.push(nb);
    }
  }
  if (!found) return { nodeSet, edgeKeys };
  let cur = target.id;
  while (cur !== null && cur !== undefined) {
    const prev = parent.get(cur);
    if (!alloc.has(cur)) nodeSet.add(cur);
    if (prev !== null && prev !== undefined) edgeKeys.add(edgeKey(prev, cur));
    cur = prev;
  }
  return { nodeSet, edgeKeys };
}

export function updateHoverPath(node) {
  const res = computeHoverPath(node);
  treeView.hoverPathNodes = res.nodeSet;
  treeView.hoverPathEdgeKeys = res.edgeKeys;
}

export function computeTreeMatches() {
  const q = String(state.treeSearch || "").trim().toLowerCase();
  const filt = state.treeFilter || "all";
  const alloc = getAllocatedSet();
  const curAsc = activeTreeAsc();
  const variants = activeNodeVariants();
  const kindRank = { keystone: 0, notable: 1, jewel: 2, normal: 3, start: 4 };
  const hits = [];
  for (const n of treeView.nodeList) {
    if (n.kind === "start") continue;
    const isAlloc = alloc.has(n.id);
    if (!isAlloc && !isNodeUnlocked(n, alloc, null)) continue;
    if (!isVariantNodeVisible(n, alloc, variants)) continue;
    if (n.asc && !isAlloc) {
      if (curAsc) {
        if (!nodeBelongsToAsc(n, curAsc) && !q) continue;
        if (isAscHidden(n.asc) && !nodeBelongsToAsc(n, curAsc)) continue;
      } else if (isAscHidden(n.asc)) {
        continue;
      }
    }
    if (filt === "allocated" && !isAlloc) continue;
    if (filt === "keystone" && n.kind !== "keystone") continue;
    if (filt === "notable" && n.kind !== "notable") continue;
    if (filt === "ascendancy" && !n.asc) continue;
    const eff = resolveTreeNode(n);
    const nl = eff.name.toLowerCase();
    const sl = eff.stats.join(" ").toLowerCase();
    const vl = eff.variantOptions.map((o) => `${o.name} ${o.stats.join(" ")}`).join(" ").toLowerCase();
    if (q && !nl.includes(q) && !sl.includes(q) && !vl.includes(q)) continue;
    let mr = 3;
    if (q) {
      if (nl === q) mr = 0;
      else if (nl.startsWith(q)) mr = 1;
      else if (nl.includes(q)) mr = 2;
    }
    hits.push({ n, rank: [mr, n.asc && filt !== "ascendancy" ? 1 : 0, kindRank[n.kind] ?? 4, nl] });
  }
  hits.sort((a, b) => {
    for (let i = 0; i < 4; i++) {
      if (a.rank[i] < b.rank[i]) return -1;
      if (a.rank[i] > b.rank[i]) return 1;
    }
    return 0;
  });
  const out = hits.slice(0, 60).map((h) => h.n);
  treeView.matchIds = new Set(q || filt !== "all" ? out.map((n) => n.id) : []);
  return out;
}

export function traceTreeEdge(ctx, e, na, nb, s, tx, ty, dx = 0, dy = 0) {
  if (e.length >= 7) {
    const cx = (e[2] + dx) * s + tx;
    const cy = (e[3] + dy) * s + ty;
    const r = e[4] * s;
    const a1 = e[5];
    const a2 = e[6];
    ctx.moveTo(cx + Math.cos(a1) * r, cy + Math.sin(a1) * r);
    ctx.arc(cx, cy, r, a1, a2, false);
  } else {
    ctx.moveTo((na.x + dx) * s + tx, (na.y + dy) * s + ty);
    ctx.lineTo((nb.x + dx) * s + tx, (nb.y + dy) * s + ty);
  }
}

export function isEdgeAllocated(na, nb, alloc) {
  const aOn = alloc.has(na.id);
  const bOn = alloc.has(nb.id);
  if (aOn && bOn) return true;
  if (aOn && nb.kind === "start" && !!nb.asc) return true;
  if (bOn && na.kind === "start" && !!na.asc) return true;
  return false;
}

export function computeAiRouteOverlay() {
  const edgeKeys = new Set();
  const directedEdges = [];
  const travelIds = new Set();
  const targetById = new Map();
  const ascRecommended = new Set();
  const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
  if (!state.showAiRoute || !list.length) {
    return { edgeKeys, directedEdges, travelIds, targetById, ascRecommended };
  }
  const focusId = state.aiRouteFocusId !== null ? Number(state.aiRouteFocusId) : null;
  const alloc = getAllocatedSet();
  const idxMap = new Map();
  list.forEach((item, idx) => {
    if (item && Number.isFinite(Number(item.id))) idxMap.set(Number(item.id), idx + 1);
  });
  const activeItems = list.filter((it) => it && !it.allocated && !alloc.has(Number(it.id)));
  const focusOnly = focusId !== null && activeItems.some((it) => Number(it.id) === focusId);

  for (const item of activeItems) {
    const tid = Number(item.id);
    const isFocused = focusId === tid;
    if (item.ascendancy) ascRecommended.add(String(item.ascendancy));
    if (!focusOnly || isFocused) {
      targetById.set(tid, { num: idxMap.get(tid) || 1, item, focused: isFocused });
      for (const pid of item.path || []) travelIds.add(Number(pid));
      for (const pair of item.edges || []) {
        if (!Array.isArray(pair) || pair.length < 2) continue;
        const u = Number(pair[0]);
        const v = Number(pair[1]);
        const ek = edgeKey(u, v);
        if (!edgeKeys.has(ek)) {
          edgeKeys.add(ek);
          directedEdges.push([u, v, isFocused]);
        }
      }
    }
  }
  return { edgeKeys, directedEdges, travelIds, targetById, ascRecommended };
}

export function drawEdgeArrow(ctx, e, fromNode, toNode, s, tx, ty, dx, dy, color, size) {
  if (!fromNode || !toNode || size < 3.5) return;
  let mx = 0;
  let my = 0;
  let ang = 0;
  if (e && e.length >= 7) {
    const cxW = e[2] + dx;
    const cyW = e[3] + dy;
    const rW = e[4];
    const a1 = e[5];
    const a2 = e[6];
    const midA = (a1 + a2) / 2;
    mx = (cxW + Math.cos(midA) * rW) * s + tx;
    my = (cyW + Math.sin(midA) * rW) * s + ty;
    const x1 = e[2] + Math.cos(a1) * rW;
    const y1 = e[3] + Math.sin(a1) * rW;
    const x2 = e[2] + Math.cos(a2) * rW;
    const y2 = e[3] + Math.sin(a2) * rW;
    const d1 = Math.hypot(fromNode.x - x1, fromNode.y - y1);
    const d2 = Math.hypot(fromNode.x - x2, fromNode.y - y2);
    ang = d1 <= d2 ? midA + Math.PI / 2 : midA - Math.PI / 2;
  } else {
    mx = ((fromNode.x + toNode.x) / 2 + dx) * s + tx;
    my = ((fromNode.y + toNode.y) / 2 + dy) * s + ty;
    ang = Math.atan2(toNode.y - fromNode.y, toNode.x - fromNode.x);
  }
  ctx.save();
  ctx.translate(mx, my);
  ctx.rotate(ang);
  ctx.beginPath();
  ctx.moveTo(size, 0);
  ctx.lineTo(-size * 0.72, -size * 0.62);
  ctx.lineTo(-size * 0.72, size * 0.62);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();
  ctx.restore();
}

export function drawTreeCanvas() {
  const canvas = $("tree-canvas");
  if (!canvas || !state.treeData) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const rect = canvas.getBoundingClientRect();
  const w = rect.width;
  const h = rect.height;
  if (w < 10 || h < 10) return;

  const alloc = getAllocatedSet();
  const near = treeView.nearbyIds;
  const matches = treeView.matchIds;
  const hpNodes = treeView.hoverPathNodes;
  const hpEdges = treeView.hoverPathEdgeKeys;
  const aiOverlay = computeAiRouteOverlay();
  const curAsc = activeTreeAsc();
  const variants = activeNodeVariants();
  const hoverId = treeView.hoverId;
  const hoverNode = hoverId !== null ? treeView.nodeMap.get(hoverId) : null;
  const activeHub = findActiveClassStart();
  const s = treeView.scale;
  const tx = treeView.tx;
  const ty = treeView.ty;
  const toSx = (x) => x * s + tx;
  const toSy = (y) => y * s + ty;

  ctx.fillStyle = "#121215";
  ctx.fillRect(0, 0, w, h);
  const g = ctx.createRadialGradient(toSx(0), toSy(0), 20 * s, toSx(0), toSy(0), 14000 * s);
  g.addColorStop(0, curAsc ? "rgba(143, 147, 240, 0.075)" : "rgba(230, 198, 86, 0.045)");
  g.addColorStop(0.7, "rgba(47, 127, 214, 0.025)");
  g.addColorStop(1, "rgba(18, 18, 21, 0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, w, h);

  // Central ring (6-class ring or active centered Ascendancy medallion at (0, 0))
  ctx.save();
  ctx.beginPath();
  ctx.arc(toSx(0), toSy(0), (curAsc ? 1380 : 1480) * s, 0, Math.PI * 2);
  if (curAsc) {
    ctx.fillStyle = "rgba(143, 147, 240, 0.075)";
    ctx.fill();
    ctx.strokeStyle = "rgba(164, 168, 255, 0.45)";
    ctx.setLineDash([5, 5]);
    ctx.lineWidth = Math.max(1.2, 16 * s);
    ctx.stroke();
  } else {
    ctx.strokeStyle = "rgba(120, 128, 152, 0.20)";
    ctx.lineWidth = Math.max(1, 22 * s);
    ctx.stroke();
  }
  ctx.restore();

  if (curAsc) {
    ctx.save();
    ctx.font = `600 ${Math.max(10, Math.min(14, 260 * s))}px "Inter", "Segoe UI", sans-serif`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillStyle = "rgba(210, 212, 255, 0.78)";
    ctx.fillText(curAsc.toUpperCase(), toSx(0), toSy(0));
    ctx.restore();
  }

  // Batch edges into layers (exact curved orbital arcs + straight lines)
  const layerMain = [];
  const layerAscAct = [];
  const layerHover = [];
  const layerAi = [];
  const layerAllocMain = [];
  const layerAllocAsc = [];
  const edgeLookup = new Map();

  for (const e of state.treeData.edges || []) {
    const a = e[0];
    const b = e[1];
    const na = treeView.nodeMap.get(a);
    const nb = treeView.nodeMap.get(b);
    if (!na || !nb) continue;
    if (!isNodeVisibleOnCanvas(na, alloc, curAsc, variants, hoverId)) continue;
    if (!isNodeVisibleOnCanvas(nb, alloc, curAsc, variants, hoverId)) continue;
    const off = getEdgeRenderOffset(na, nb, curAsc);
    const pa = getNodeRenderPos(na, curAsc);
    const pb = getNodeRenderPos(nb, curAsc);
    const pad = e.length >= 7 ? e[4] * s + 30 : 40;
    const ax = toSx(pa.x), ay = toSy(pa.y), bx = toSx(pb.x), by = toSy(pb.y);
    if (Math.max(ax, bx) < -pad || Math.min(ax, bx) > w + pad || Math.max(ay, by) < -pad || Math.min(ay, by) > h + pad) continue;

    const ek = edgeKey(a, b);
    const isAsc = !!(na.asc || nb.asc);
    edgeLookup.set(ek, [e, off.dx, off.dy]);
    if (isEdgeAllocated(na, nb, alloc)) {
      (isAsc ? layerAllocAsc : layerAllocMain).push([e, na, nb, off.dx, off.dy]);
    } else if (aiOverlay.edgeKeys.has(ek)) {
      layerAi.push([e, na, nb, off.dx, off.dy]);
    } else if (hpEdges.has(ek)) {
      layerHover.push([e, na, nb, off.dx, off.dy]);
    } else if (isAsc) {
      layerAscAct.push([e, na, nb, off.dx, off.dy]);
    } else {
      layerMain.push([e, na, nb, off.dx, off.dy]);
    }
  }

  const strokeLayer = (items, color, width) => {
    if (!items.length) return;
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    for (const [e, na, nb, dx, dy] of items) traceTreeEdge(ctx, e, na, nb, s, tx, ty, dx, dy);
    ctx.stroke();
  };
  const baseW = Math.max(0.75, Math.min(2.6, s * 13));
  let hasAllocInCurAsc = false;
  if (curAsc) {
    for (const id of alloc) {
      const an = treeView.nodeMap.get(id);
      if (an && an.kind !== "start" && an.asc && nodeBelongsToAsc(an, curAsc)) {
        hasAllocInCurAsc = true;
        break;
      }
    }
  }
  strokeLayer(layerMain, "#3a3a46", baseW);
  strokeLayer(layerAscAct, "rgba(116, 122, 174, 0.28)", baseW);

  // Optional hover/allocated connectors for Master at Arms Weapon Mastery (isHideConnection) nodes
  if (curAsc === "Master at Arms" && treeView.nodeMap.has(50042)) {
    const man = treeView.nodeMap.get(50042);
    const mp = getNodeRenderPos(man, curAsc);
    const mNbs = treeView.adj.get(50042) || [];
    ctx.save();
    ctx.setLineDash([4, 4]);
    for (const nbId of mNbs) {
      const nb = treeView.nodeMap.get(nbId);
      if (!nb || !nb.asc) continue;
      const isMaAlloc = alloc.has(50042) && alloc.has(nbId);
      if (hoverId !== 50042 && hoverId !== nbId && !isMaAlloc && !aiOverlay.targetById.has(nbId)) continue;
      const np = getNodeRenderPos(nb, curAsc);
      ctx.beginPath();
      ctx.moveTo(toSx(mp.x), toSy(mp.y));
      ctx.lineTo(toSx(np.x), toSy(np.y));
      ctx.strokeStyle = isMaAlloc ? "rgba(255, 224, 102, 0.85)" : aiOverlay.targetById.has(nbId) ? "rgba(52, 211, 153, 0.85)" : "rgba(143, 147, 240, 0.34)";
      ctx.lineWidth = Math.max(1.2, baseW * (isMaAlloc ? 1.5 : 1.0));
      ctx.stroke();
    }
    ctx.restore();
  }

  // Draw starter spokes from the 6 class start hubs (only light gold when allocated & active!)
  for (const cs of treeView.classStarts) {
    const isAct = activeHub && Number(activeHub.id) === Number(cs.id);
    const hx = toSx(cs.x);
    const hy = toSy(cs.y);
    for (const lid of cs.linked || []) {
      const ln = treeView.nodeMap.get(Number(lid));
      if (!ln) continue;
      const ek = edgeKey(Number(cs.id), Number(lid));
      const isAllocSpoke = alloc.has(Number(lid)) && (!activeHub || isAct);
      const isHoverSpoke = hpEdges.has(ek);
      const isAiSpoke = aiOverlay.edgeKeys.has(ek);
      if (isAllocSpoke) {
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "rgba(255, 216, 89, 0.26)";
        ctx.lineWidth = Math.max(4.4, Math.min(8.4, s * 54));
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "#ffe066";
        ctx.lineWidth = Math.max(2.0, Math.min(4.0, s * 26));
        ctx.stroke();
      } else if (isAiSpoke) {
        ctx.save();
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "rgba(52, 211, 153, 0.28)";
        ctx.lineWidth = Math.max(4.6, Math.min(8.6, s * 54));
        ctx.stroke();
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "#34d399";
        ctx.lineWidth = Math.max(2.0, Math.min(3.8, s * 26));
        ctx.stroke();
        ctx.restore();
      } else if (isHoverSpoke) {
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = Math.max(1.6, Math.min(3.4, s * 22));
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(hx, hy);
        ctx.lineTo(toSx(ln.x), toSy(ln.y));
        ctx.strokeStyle = "#3a3a46";
        ctx.lineWidth = Math.max(0.8, baseW);
        ctx.stroke();
      }
    }
  }

  // Bridge spoke from active class start hub to centered Ascendancy start node
  if (curAsc && activeHub) {
    const ascStart = treeView.nodeList.find((n) => n.kind === "start" && n.asc && nodeBelongsToAsc(n, curAsc));
    if (ascStart) {
      const asp = getNodeRenderPos(ascStart, curAsc);
      const isHoverAsc = !hasAllocInCurAsc && hpNodes.size > 0 && hoverNode && hoverNode.asc && nodeBelongsToAsc(hoverNode, curAsc);
      const isAiAsc = !hasAllocInCurAsc && aiOverlay.ascRecommended.has(curAsc);
      ctx.save();
      if (hasAllocInCurAsc) {
        ctx.beginPath();
        ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
        ctx.lineTo(toSx(asp.x), toSy(asp.y));
        ctx.strokeStyle = "rgba(255, 216, 89, 0.30)";
        ctx.lineWidth = Math.max(5.0, Math.min(9.5, s * 62));
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
        ctx.lineTo(toSx(asp.x), toSy(asp.y));
        ctx.strokeStyle = "#ffe066";
        ctx.lineWidth = Math.max(2.4, Math.min(4.6, s * 30));
        ctx.stroke();
      } else if (isAiAsc) {
        ctx.setLineDash([6, 4]);
        ctx.beginPath();
        ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
        ctx.lineTo(toSx(asp.x), toSy(asp.y));
        ctx.strokeStyle = "rgba(52, 211, 153, 0.85)";
        ctx.lineWidth = Math.max(1.8, Math.min(3.4, s * 22));
        ctx.stroke();
      } else if (isHoverAsc) {
        ctx.beginPath();
        ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
        ctx.lineTo(toSx(asp.x), toSy(asp.y));
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = Math.max(1.6, Math.min(3.2, s * 20));
        ctx.stroke();
      } else {
        ctx.beginPath();
        ctx.moveTo(toSx(activeHub.x), toSy(activeHub.y));
        ctx.lineTo(toSx(asp.x), toSy(asp.y));
        ctx.strokeStyle = "rgba(143, 147, 240, 0.34)";
        ctx.lineWidth = Math.max(1.2, Math.min(2.4, s * 16));
        ctx.stroke();
      }
      ctx.restore();
    }
  }

  strokeLayer(layerHover, "#38bdf8", Math.max(1.8, Math.min(3.8, s * 24)));
  // Emerald AI recommended passive route (glow + crisp dashed line + directional arrows)
  if (layerAi.length) {
    strokeLayer(layerAi, "rgba(52, 211, 153, 0.28)", Math.max(4.8, Math.min(9.0, s * 58)));
    ctx.save();
    ctx.setLineDash([6, 4]);
    strokeLayer(layerAi, "#34d399", Math.max(2.1, Math.min(4.0, s * 26)));
    ctx.restore();
  }
  if (aiOverlay.directedEdges.length && s >= 0.032) {
    const arrowSize = Math.max(4.0, Math.min(7.5, s * 52));
    for (const [u, v] of aiOverlay.directedEdges) {
      const na = treeView.nodeMap.get(u);
      const nb = treeView.nodeMap.get(v);
      if (!na || !nb) continue;
      if (!isNodeVisibleOnCanvas(na, alloc, curAsc, variants, hoverId)) continue;
      if (!isNodeVisibleOnCanvas(nb, alloc, curAsc, variants, hoverId)) continue;
      const foundEdge = edgeLookup.get(edgeKey(u, v));
      if (foundEdge) {
        drawEdgeArrow(ctx, foundEdge[0], na, nb, s, tx, ty, foundEdge[1], foundEdge[2], "#6ee7b7", arrowSize);
      } else {
        const off = getEdgeRenderOffset(na, nb, curAsc);
        drawEdgeArrow(ctx, null, na, nb, s, tx, ty, off.dx, off.dy, "#6ee7b7", arrowSize);
      }
    }
  }
  strokeLayer(layerAllocMain, "#f0cf5e", Math.max(2.0, Math.min(4.0, s * 26)));
  // High-contrast golden glow + crisp luminous core on allocated Ascendancy paths
  strokeLayer(layerAllocAsc, "rgba(255, 216, 89, 0.30)", Math.max(5.0, Math.min(9.5, s * 62)));
  strokeLayer(layerAllocAsc, "#ffe066", Math.max(2.4, Math.min(4.6, s * 30)));

  // Draw the 6 central class-pair start medallions
  for (const cs of treeView.classStarts) {
    const hx = toSx(cs.x);
    const hy = toSy(cs.y);
    const r = Math.max(3.8, 70 * s);
    if (hx < -30 || hx > w + 30 || hy < -30 || hy > h + 30) continue;
    const isAct = activeHub && Number(activeHub.id) === Number(cs.id);
    ctx.beginPath();
    ctx.arc(hx, hy, r, 0, Math.PI * 2);
    ctx.fillStyle = isAct ? "#2f7fd6" : "#2b303c";
    ctx.fill();
    ctx.lineWidth = isAct ? 2.2 : 1.4;
    ctx.strokeStyle = isAct ? "#d7ebff" : "#6f7b96";
    ctx.stroke();
    if (isAct || s >= 0.032) {
      ctx.font = `600 ${Math.max(9, Math.min(11, 280 * s))}px "Inter", "Segoe UI", sans-serif`;
      ctx.textAlign = "center";
      ctx.textBaseline = "bottom";
      const lbl = (cs.classes || []).join(" / ");
      ctx.lineWidth = 3;
      ctx.strokeStyle = "rgba(18, 18, 21, 0.9)";
      ctx.strokeText(lbl, hx, hy - r - 4);
      ctx.fillStyle = isAct ? "#ffffff" : "#98a2bd";
      ctx.fillText(lbl, hx, hy - r - 4);
    }
  }

  // Draw nodes with exact PoE2 tree-space proportions (centered ascendancy when active)
  const labelsToDraw = [];
  const aiBadges = [];
  for (const n of treeView.nodeList) {
    if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, hoverId)) continue;
    const isAlloc = alloc.has(n.id);
    const pos = getNodeRenderPos(n, curAsc);
    const sx = toSx(pos.x);
    const sy = toSy(pos.y);
    if (sx < -28 || sx > w + 28 || sy < -28 || sy > h + 28) continue;
    const isNear = near.has(n.id);
    const isHit = matches.has(n.id);
    const isHover = hoverId === n.id;
    const isPicked = treeView.pickerNodeId === n.id;
    const isOnHoverPath = hpNodes.has(n.id);
    const isAiTravel = !isAlloc && aiOverlay.travelIds.has(n.id);
    const aiTarget = !isAlloc ? aiOverlay.targetById.get(n.id) : null;
    const hasChoices = nodeHasChoices(n);
    const isUnseenPreview = !isAlloc && hoverId === 5571 && (treeView.unlockReqs[String(n.id)] || []).includes(5571);

    let r = 18 * s;
    if (n.kind === "keystone") r = Math.max(3.0, 42 * s);
    else if (n.kind === "jewel") r = Math.max(2.4, 34 * s);
    else if (n.kind === "notable") r = Math.max(2.0, 28 * s);
    else if (n.kind === "start") r = Math.max(2.8, 36 * s);
    else if (n.isAttr) r = Math.max(1.4, 22 * s);
    else r = Math.max(1.15, 18 * s);

    ctx.save();
    if (isUnseenPreview) ctx.globalAlpha = 0.72;

    if (isAlloc && n.kind !== "start") {
      ctx.beginPath();
      ctx.arc(sx, sy, r + Math.max(n.asc ? 3.5 : 2.5, r * (n.asc ? 0.45 : 0.35)), 0, Math.PI * 2);
      ctx.fillStyle = n.asc ? "rgba(255, 216, 89, 0.34)" : "rgba(230, 198, 86, 0.24)";
      ctx.fill();
    } else if (n.kind === "start" && n.asc && hasAllocInCurAsc) {
      ctx.beginPath();
      ctx.arc(sx, sy, r + 4, 0, Math.PI * 2);
      ctx.fillStyle = "rgba(255, 216, 89, 0.30)";
      ctx.fill();
    }
    if (aiTarget) {
      ctx.beginPath();
      ctx.arc(sx, sy, r + (aiTarget.focused ? 6.5 : 5.0), 0, Math.PI * 2);
      ctx.fillStyle = "rgba(52, 211, 153, 0.26)";
      ctx.fill();
      ctx.strokeStyle = "#34d399";
      ctx.lineWidth = aiTarget.focused ? 2.4 : 1.9;
      ctx.stroke();
    } else if (isAiTravel && !isHover) {
      ctx.beginPath();
      ctx.arc(sx, sy, r + 3.0, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(52, 211, 153, 0.9)";
      ctx.lineWidth = 1.7;
      ctx.stroke();
    }
    if (isHit && !isHover) {
      ctx.beginPath();
      ctx.arc(sx, sy, r + 3.5, 0, Math.PI * 2);
      ctx.strokeStyle = "#2f7fd6";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    if (isOnHoverPath && !isAlloc && !isHover) {
      ctx.beginPath();
      ctx.arc(sx, sy, r + 2.8, 0, Math.PI * 2);
      ctx.strokeStyle = "#38bdf8";
      ctx.lineWidth = 1.8;
      ctx.stroke();
    }
    if (isNear && !isAlloc && !aiTarget && s >= 0.025) {
      ctx.save();
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.arc(sx, sy, r + 3.5, 0, Math.PI * 2);
      ctx.strokeStyle = "#5b9a62";
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }
    if (hasChoices && s >= 0.025) {
      ctx.save();
      ctx.setLineDash([3, 3]);
      ctx.beginPath();
      ctx.arc(sx, sy, r + 3.2, 0, Math.PI * 2);
      ctx.strokeStyle = "rgba(56, 189, 248, 0.85)";
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }

    ctx.beginPath();
    if (n.kind === "jewel") {
      ctx.moveTo(sx, sy - r);
      ctx.lineTo(sx + r, sy);
      ctx.lineTo(sx, sy + r);
      ctx.lineTo(sx - r, sy);
      ctx.closePath();
    } else {
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
    }

    if (isAlloc) {
      if (n.asc) {
        ctx.fillStyle = n.kind === "keystone" ? "#ff9f43" : "#ffd859";
        ctx.fill();
        ctx.lineWidth = Math.max(2.0, Math.min(3.4, r * 0.32));
        ctx.strokeStyle = "#ffffff";
        ctx.stroke();
      } else {
        ctx.fillStyle = n.kind === "keystone" ? "#e5893d" : n.kind === "jewel" ? "#4db6ac" : "#f0cf5e";
        ctx.fill();
        ctx.lineWidth = Math.max(1.6, Math.min(2.6, r * 0.26));
        ctx.strokeStyle = "#fff6d6";
        ctx.stroke();
      }
      if (n.asc && r >= 4 && (n.kind === "notable" || n.kind === "keystone" || hasChoices)) {
        ctx.beginPath();
        ctx.arc(sx, sy, Math.max(1.6, r * 0.30), 0, Math.PI * 2);
        ctx.fillStyle = "#fffbe6";
        ctx.fill();
      }
    } else if (n.kind === "start") {
      ctx.fillStyle = hasAllocInCurAsc ? "#3a3117" : "#23263a";
      ctx.fill();
      ctx.lineWidth = hasAllocInCurAsc ? 2.4 : 1.6;
      ctx.strokeStyle = hasAllocInCurAsc ? "#ffe066" : "#8f95d6";
      ctx.stroke();
    } else if (n.asc) {
      if (n.kind === "keystone") {
        ctx.fillStyle = "#59361f";
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = "#b56a30";
        ctx.stroke();
      } else if (n.kind === "notable") {
        ctx.fillStyle = "#363b5e";
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = "#7c83be";
        ctx.stroke();
      } else {
        ctx.fillStyle = "#282c44";
        ctx.fill();
        if (r >= 2.0) {
          ctx.lineWidth = 1.2;
          ctx.strokeStyle = "#5a6190";
          ctx.stroke();
        }
      }
    } else {
      if (n.kind === "keystone") {
        ctx.fillStyle = "#8f5425";
        ctx.fill();
        if (r >= 2.2) {
          ctx.lineWidth = 1.0;
          ctx.strokeStyle = "#c2783c";
          ctx.stroke();
        }
      } else if (n.kind === "notable") {
        ctx.fillStyle = "#6d6138";
        ctx.fill();
        if (r >= 2.2) {
          ctx.lineWidth = 0.9;
          ctx.strokeStyle = "#9a8a52";
          ctx.stroke();
        }
      } else if (n.kind === "jewel") {
        ctx.fillStyle = "#2e6e68";
        ctx.fill();
        if (r >= 2.2) {
          ctx.lineWidth = 0.9;
          ctx.strokeStyle = "#4da49b";
          ctx.stroke();
        }
      } else if (n.isAttr) {
        ctx.fillStyle = "#464656";
        ctx.fill();
        if (r >= 2.2) {
          ctx.lineWidth = 0.8;
          ctx.strokeStyle = "#16161a";
          ctx.stroke();
        }
      } else {
        ctx.fillStyle = "#383844";
        ctx.fill();
        if (r >= 2.2) {
          ctx.lineWidth = 0.8;
          ctx.strokeStyle = "#16161a";
          ctx.stroke();
        }
      }
    }

    if (hasChoices && s >= 0.03) {
      ctx.beginPath();
      ctx.arc(sx + r * 0.78, sy + r * 0.78, Math.max(2.4, Math.min(4.0, r * 0.28)), 0, Math.PI * 2);
      ctx.fillStyle = "#38bdf8";
      ctx.fill();
      ctx.lineWidth = 1.2;
      ctx.strokeStyle = "#121215";
      ctx.stroke();
    }

    if (isHover || isPicked) {
      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(sx, sy, r + (isPicked ? 5.5 : 4.5), 0, Math.PI * 2);
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 2;
      ctx.stroke();
    }
    ctx.restore();

    if (aiTarget) {
      aiBadges.push({ sx: sx + r + 5, sy: sy - r - 4, num: aiTarget.num });
    }

    if (
      isHover
      || isPicked
      || !!aiTarget
      || (n.kind === "keystone" && s >= 0.045)
      || (n.asc && isAlloc && n.kind !== "normal" && s >= 0.045)
      || (n.kind === "notable" && ((isAlloc && s >= 0.055) || (n.asc && s >= 0.085) || s >= 0.14))
      || (isHit && s >= 0.05)
    ) {
      const eff = resolveTreeNode(n);
      const lblName = aiTarget?.item?.name || eff.name;
      if (lblName) {
        labelsToDraw.push({
          sx,
          sy: sy - r - 5,
          name: lblName,
          highlight: isHover || isPicked || isHit,
          isAlloc,
          isAi: !!aiTarget,
          isAsc: !!n.asc,
        });
      }
    }
  }

  if (aiBadges.length) {
    ctx.save();
    ctx.font = '700 10px "Inter", "Segoe UI", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (const b of aiBadges) {
      ctx.beginPath();
      ctx.arc(b.sx, b.sy, 8.5, 0, Math.PI * 2);
      ctx.fillStyle = "#103b2c";
      ctx.fill();
      ctx.lineWidth = 1.6;
      ctx.strokeStyle = "#34d399";
      ctx.stroke();
      ctx.fillStyle = "#a7f3d0";
      ctx.fillText(String(b.num), b.sx, b.sy + 0.5);
    }
    ctx.restore();
  }

  if (labelsToDraw.length) {
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    for (const lbl of labelsToDraw.slice(0, 80)) {
      ctx.font = `${lbl.isAlloc || lbl.isAi || lbl.highlight ? "600" : "500"} 11px "Inter", "Segoe UI", sans-serif`;
      ctx.lineWidth = lbl.isAlloc || lbl.isAi ? 3.5 : 3;
      ctx.strokeStyle = "rgba(18, 18, 21, 0.94)";
      ctx.strokeText(lbl.name, lbl.sx, lbl.sy);
      ctx.fillStyle = lbl.highlight ? "#ffffff" : lbl.isAi ? "#6ee7b7" : lbl.isAlloc ? "#fff8dc" : lbl.isAsc ? "#a9b0cc" : "#e5e5ea";
      ctx.fillText(lbl.name, lbl.sx, lbl.sy);
    }
  }
}

export function findHitNode(px, py) {
  const s = treeView.scale;
  const tx = treeView.tx;
  const ty = treeView.ty;
  const alloc = getAllocatedSet();
  const curAsc = activeTreeAsc();
  const variants = activeNodeVariants();
  let best = null;
  let bestDist = Math.max(10, Math.min(22, 46 * s));
  for (const n of treeView.nodeList) {
    if (n.kind === "start") continue;
    if (!isNodeVisibleOnCanvas(n, alloc, curAsc, variants, treeView.hoverId)) continue;
    const p = getNodeRenderPos(n, curAsc);
    const dx = p.x * s + tx - px;
    const dy = p.y * s + ty - py;
    const d = Math.hypot(dx, dy);
    if (d < bestDist - 0.5 || (Math.abs(d - bestDist) <= 0.5 && n.asc && !best?.asc)) {
      bestDist = d;
      best = n;
    }
  }
  return best;
}

export function closeVariantPicker() {
  treeView.pickerNodeId = null;
  const pop = $("tree-variant-popover");
  if (pop) {
    pop.hidden = true;
    pop.innerHTML = "";
  }
  if ($("view-passives")?.classList.contains("active")) drawTreeCanvas();
}

export function openVariantPicker(node, px, py) {
  const pop = $("tree-variant-popover");
  const card = pop?.parentElement;
  if (!pop || !card || !node) return;
  const tip = $("tree-tooltip");
  if (tip) tip.hidden = true;

  const alloc = getAllocatedSet();
  const curAsc = activeTreeAsc();
  const eff = resolveTreeNode(node);
  const effAsc = effectiveAscName(node);
  const isAlloc = alloc.has(node.id);
  const choiceIds = treeView.choiceGroups[String(node.id)] || [];
  const choiceKids = choiceIds.map((id) => treeView.nodeMap.get(Number(id))).filter(Boolean);
  const isVarNode = eff.variantOptions.length > 0;
  const isHubNode = !isVarNode && choiceKids.length > 0;
  if (!isVarNode && !isHubNode) return;

  treeView.pickerNodeId = node.id;
  let bodyHtml = "";
  let count = 0;
  let canUnalloc = isAlloc;

  if (isVarNode) {
    count = eff.variantOptions.length;
    bodyHtml = eff.variantOptions.map((o) => {
      const isSel = isAlloc && o.effectId === eff.selectedEffectId;
      const stHtml = (o.stats || []).length
        ? `<div class="tree-vp-opt-stats">${esc(o.stats.slice(0, 6).join(" · "))}</div>`
        : "";
      return `<button type="button" class="tree-vp-opt${isSel ? " active" : ""}" data-vp-eid="${o.effectId}">
        <div class="tree-vp-opt-title"><span>${esc(o.label || o.name || `#${o.effectId}`)}</span>${isSel ? `<span class="tree-vp-opt-check">✓</span>` : ""}</div>
        ${stHtml}
      </button>`;
    }).join("");
  } else {
    count = choiceKids.length;
    if (choiceKids.some((k) => alloc.has(k.id))) canUnalloc = true;
    bodyHtml = choiceKids.map((kid) => {
      const keff = resolveTreeNode(kid);
      const isSel = alloc.has(kid.id);
      const stHtml = (keff.stats || []).length
        ? `<div class="tree-vp-opt-stats">${esc(keff.stats.slice(0, 6).join(" · "))}</div>`
        : "";
      return `<button type="button" class="tree-vp-opt${isSel ? " active" : ""}" data-vp-kid="${kid.id}">
        <div class="tree-vp-opt-title"><span>${esc(keff.name || `#${kid.id}`)}</span>${isSel ? `<span class="tree-vp-opt-check">✓</span>` : ""}</div>
        ${stHtml}
      </button>`;
    }).join("");
  }

  const headTitle = node.name || eff.name || `#${node.id}`;
  const subTxt = `${effAsc ? `${effAsc} · ` : ""}${tr("tree_variant_choose")} (${count})`;
  const footHtml = canUnalloc
    ? `<div class="tree-vp-foot"><button type="button" class="btn-ghost small danger" id="btn-vp-unalloc">${esc(tr("tree_variant_unalloc"))}</button></div>`
    : "";

  pop.innerHTML = `<div class="tree-vp-head">
    <div><div class="tree-vp-title">${esc(headTitle)}</div><div class="tree-vp-sub">${esc(subTxt)}</div></div>
    <button type="button" class="tree-vp-close" id="btn-vp-close" aria-label="Close">×</button>
  </div>
  <div class="tree-vp-list">${bodyHtml}</div>${footHtml}`;
  pop.hidden = false;

  const p = getNodeRenderPos(node, curAsc);
  const sx = Number.isFinite(px) ? px : p.x * treeView.scale + treeView.tx;
  const sy = Number.isFinite(py) ? py : p.y * treeView.scale + treeView.ty;
  const cw = card.clientWidth;
  const ch = card.clientHeight;
  const pw = 272;
  const left = sx + 18 + pw <= cw - 8 ? sx + 18 : Math.max(8, sx - pw - 18);
  const clampedLeft = Math.min(Math.max(8, left), Math.max(8, cw - pw - 8));
  const popH = Math.min(pop.offsetHeight || 240, ch - 20);
  const clampedTop = Math.min(Math.max(8, sy - 24), Math.max(8, ch - popH - 8));
  pop.style.left = `${clampedLeft}px`;
  pop.style.top = `${clampedTop}px`;

  const closeBtn = $("btn-vp-close");
  if (closeBtn) closeBtn.onclick = () => closeVariantPicker();
  const unallocBtn = $("btn-vp-unalloc");
  if (unallocBtn) {
    unallocBtn.onclick = async () => {
      await togglePassiveNode(node.id, false);
      closeVariantPicker();
    };
  }
  pop.querySelectorAll("[data-vp-eid]").forEach((btn) => {
    btn.onclick = async () => {
      await setPassiveVariant(node.id, btn.dataset.vpEid, state.treeAutoPath);
      closeVariantPicker();
    };
  });
  pop.querySelectorAll("[data-vp-kid]").forEach((btn) => {
    btn.onclick = async () => {
      await togglePassiveNode(btn.dataset.vpKid, true);
      closeVariantPicker();
    };
  });
  drawTreeCanvas();
}

export function showTreeTooltip(node, px, py) {
  const tip = $("tree-tooltip");
  const card = tip?.parentElement;
  if (!tip || !card) return;
  if (!node || treeView.pickerNodeId !== null) {
    tip.hidden = true;
    return;
  }
  const eff = resolveTreeNode(node);
  const effAsc = effectiveAscName(node);
  const kindLbl = effAsc ? `${effAsc} · ${node.kind}` : node.kind;
  const statsHtml = eff.stats.length
    ? `<ul class="tree-tooltip-stats">${eff.stats.slice(0, 6).map((st) => `<li>${esc(st)}</li>`).join("")}</ul>`
    : "";
  const choiceKids = (treeView.choiceGroups[String(node.id)] || []).map((id) => treeView.nodeMap.get(Number(id))).filter(Boolean);
  let choicesHtml = "";
  if (eff.variantOptions.length) {
    const hint = tr("tree_variant_click_hint").replace("{n}", String(eff.variantOptions.length));
    choicesHtml = `<div class="tree-tooltip-meta" style="margin-top:4px;color:#38bdf8">${esc(hint)}</div><div class="tree-tooltip-meta">${esc(eff.variantOptions.map((o) => o.label || o.name).filter(Boolean).join(" / "))}</div>`;
  } else if (choiceKids.length) {
    const hint = tr("tree_variant_click_hint").replace("{n}", String(choiceKids.length));
    choicesHtml = `<div class="tree-tooltip-meta" style="margin-top:4px;color:#38bdf8">${esc(hint)}</div><div class="tree-tooltip-meta">${esc(choiceKids.map((k) => resolveTreeNode(k).name).filter(Boolean).join(" / "))}</div>`;
  }
  tip.innerHTML = `<div class="tree-tooltip-title">${esc(eff.name || `#${node.id}`)}</div><div class="tree-tooltip-meta">${esc(kindLbl)}</div>${statsHtml}${choicesHtml}`;
  tip.hidden = false;
  const cw = card.clientWidth;
  const ch = card.clientHeight;
  const left = Math.min(Math.max(8, px + 14), Math.max(8, cw - 268));
  const top = Math.min(Math.max(8, py + 14), Math.max(8, ch - 130));
  tip.style.left = `${left}px`;
  tip.style.top = `${top}px`;
}

export async function togglePassiveNode(nodeId, autoPath) {
  const nid = Number(nodeId);
  const node = treeView.nodeMap.get(nid);
  const wasAlloc = getAllocatedSet().has(nid);
  const curAsc = activeTreeAsc();
  let switchedAsc = false;
  if (node && node.asc && (!curAsc || !nodeBelongsToAsc(node, curAsc)) && !wasAlloc) {
    const targetAsc = node.asc;
    const meta = treeView.ascMetaMap.get(targetAsc);
    const targetCls = meta?.class_name || activeTreeClass() || "";
    await setPassiveNodes(getAllocatedIds(), targetCls, targetAsc);
    switchedAsc = true;
  }
  const res = await api().toggle_passive_node(nid, !!autoPath);
  if (!res?.ok) {
    toast(res?.error || "Failed to update node", "err");
    return;
  }
  state.treeSummary = res.summary || null;
  if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
  if (res.analysis) state.analysis = res.analysis;
  if (res.manual) state.manual = res.manual;
  if (res.profiles) state.profiles = res.profiles;
  if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
  if (wasAlloc) {
    treeView.hoverPathNodes = new Set();
    treeView.hoverPathEdgeKeys = new Set();
  } else {
    updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
  }
  hooks.renderAll();
  if (switchedAsc) fitCenterAscendancy();
}

export async function setPassiveVariant(nodeId, effectId, autoPath = state.treeAutoPath) {
  const res = await api().set_passive_variant(Number(nodeId), Number(effectId), !!autoPath);
  if (!res?.ok) {
    toast(res?.error || "Failed to update variant", "err");
    return;
  }
  state.treeSummary = res.summary || null;
  if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
  if (res.analysis) state.analysis = res.analysis;
  if (res.manual) state.manual = res.manual;
  if (res.profiles) state.profiles = res.profiles;
  if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
  updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
  hooks.renderAll();
}

export async function setPassiveNodes(nodeIds, cls, asc) {
  const res = await api().set_passive_nodes(
    nodeIds,
    cls === undefined ? null : cls,
    asc === undefined ? null : asc
  );
  if (!res?.ok) {
    toast(res?.error || "Failed to update passive tree", "err");
    return;
  }
  state.treeSummary = res.summary || null;
  if (Array.isArray(res.ai_passives)) state.aiPassives = res.ai_passives;
  if (res.analysis) state.analysis = res.analysis;
  if (res.manual) state.manual = res.manual;
  if (res.profiles) state.profiles = res.profiles;
  if (res.node_variants && state.manual) state.manual.node_variants = res.node_variants;
  updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
  hooks.renderAll();
}

export async function allocateAiRouteStep(item) {
  if (!item) return;
  if (item.variant_effect_id !== null && item.variant_effect_id !== undefined && Number.isFinite(Number(item.variant_effect_id))) {
    await setPassiveVariant(item.id, item.variant_effect_id, true);
  } else {
    await togglePassiveNode(item.id, true);
  }
}

export function fitBoxOnTreeCanvas(nodeIds) {
  const canvas = $("tree-canvas");
  if (!canvas || !state.treeData) return;
  const rect = canvas.getBoundingClientRect();
  const cw = Math.max(100, rect.width || 720);
  const ch = Math.max(100, rect.height || 520);
  const curAsc = activeTreeAsc();
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const rawId of nodeIds || []) {
    const id = Number(rawId);
    const n = treeView.nodeMap.get(id);
    let p = null;
    if (n) {
      p = getNodeRenderPos(n, curAsc);
    } else {
      const cs = treeView.classStarts.find((x) => Number(x.id) === id);
      if (cs) p = { x: Number(cs.x), y: Number(cs.y) };
    }
    if (!p) continue;
    if (p.x < minX) minX = p.x;
    if (p.x > maxX) maxX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.y > maxY) maxY = p.y;
  }
  if (!Number.isFinite(minX)) {
    if (curAsc) fitCenterAscendancy();
    else fitTreeView();
    return;
  }
  const spanX = Math.max(420, maxX - minX + 460);
  const spanY = Math.max(420, maxY - minY + 460);
  const scale = Math.max(0.015, Math.min(0.32, Math.min((cw * 0.72) / spanX, (ch * 0.72) / spanY)));
  treeView.scale = scale;
  treeView.tx = cw / 2 - ((minX + maxX) / 2) * scale;
  treeView.ty = ch / 2 - ((minY + maxY) / 2) * scale;
  drawTreeCanvas();
}

export async function focusAiRouteStep(targetId) {
  const tid = Number(targetId);
  const item = (state.aiPassives || []).find((x) => Number(x.id) === tid);
  state.showAiRoute = true;
  state.aiRouteFocusId = Number.isFinite(tid) ? tid : null;
  if (!$("view-passives")?.classList.contains("active")) {
    switchView("passives");
  }
  await ensureTreeLoaded();
  const curAsc = activeTreeAsc();
  if (item && item.ascendancy && (!curAsc || curAsc.toLowerCase() !== String(item.ascendancy).toLowerCase())) {
    const meta = treeView.ascMetaMap.get(item.ascendancy);
    const cls = meta?.class_name || activeTreeClass() || "";
    treeView.lastSyncedAsc = item.ascendancy;
    treeView.lastSyncedCls = cls;
    await setPassiveNodes(getAllocatedIds(), cls, item.ascendancy);
  }
  hooks.renderTreeSidebar();
  requestAnimationFrame(() => {
    resizeTreeCanvas();
    if (item && !item.allocated) {
      const ids = [];
      if (item.seed_id !== null && item.seed_id !== undefined) ids.push(item.seed_id);
      for (const pid of item.path || []) ids.push(pid);
      ids.push(item.id);
      fitBoxOnTreeCanvas(ids);
    } else if (Number.isFinite(tid)) {
      focusTreeNode(tid);
    } else {
      drawTreeCanvas();
    }
  });
}

