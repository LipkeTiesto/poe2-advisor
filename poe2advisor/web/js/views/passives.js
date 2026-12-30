// Passive Skill Tree sidebar, AI passive route card, and canvas event wiring.
import { TREE_KIND_NAME, hooks, state, treeView } from "../state.js";
import { fill, tr } from "../i18n.js";
import { $, api, esc, switchView, toast } from "../api.js";
import {
  activeNodeVariants,
  activeTreeAsc,
  activeTreeClass,
  allocateAiRouteStep,
  closeVariantPicker,
  computeTreeMatches,
  drawTreeCanvas,
  effectiveAscName,
  ensureTreeLoaded,
  findActiveClassStart,
  findHitNode,
  fitBoxOnTreeCanvas,
  fitCenterAscendancy,
  fitTreeView,
  focusAiRouteStep,
  focusTreeNode,
  formatVariantLabel,
  getAllocatedIds,
  getAllocatedSet,
  nodeHasChoices,
  openVariantPicker,
  panToCoords,
  populateTreeClassSelects,
  resizeTreeCanvas,
  resolveActiveClassAsc,
  resolveTreeNode,
  setPassiveNodes,
  setPassiveVariant,
  showTreeTooltip,
  togglePassiveNode,
  updateHoverPath,
  updateTreeNavPill,
} from "../tree_canvas.js";

export function renderAiStepRowHtml(item, idx) {
  const isDone = !!item.allocated || getAllocatedSet().has(Number(item.id));
  const ptsTxt = isDone
    ? tr("ai_route_taken")
    : tr("ai_route_pts").replace("{n}", String(item.points ?? (item.path || []).length));
  const allocTxt = tr("ai_route_alloc").replace("{n}", String(item.points ?? (item.path || []).length));
  const trail = !isDone && Array.isArray(item.path_names) && item.path_names.length
    ? `${tr("ai_route_path_lbl")} ${item.path_names.join(" → ")}`
    : "";
  const ascBadge = item.ascendancy ? `<span class="kind-badge ascendancy">${esc(item.ascendancy)}</span>` : "";
  const isFocused = state.aiRouteFocusId !== null && Number(state.aiRouteFocusId) === Number(item.id);
  return `<div class="ai-route-step${isDone ? " is-done" : ""}${isFocused ? " is-focused" : ""}" data-route-step="${item.id}">
    <span class="ai-step-num">${isDone ? "✓" : idx + 1}</span>
    <div class="ai-step-main" data-route-focus="${item.id}">
      <div class="ai-step-title"><span>${esc(item.name || `#${item.id}`)}</span>${ascBadge}<span class="ai-step-pts">${esc(ptsTxt)}</span></div>
      ${item.reason ? `<div class="ai-step-reason">${esc(item.reason)}</div>` : ""}
      ${trail ? `<div class="ai-step-trail">${esc(trail)}</div>` : ""}
      <div class="ai-step-actions">
        <button type="button" class="btn-secondary small" data-route-locate="${item.id}">${esc(tr("ai_route_locate"))}</button>
        ${!isDone ? `<button type="button" class="btn-secondary small" data-route-alloc="${item.id}">${esc(allocTxt)}</button>` : ""}
      </div>
    </div>
  </div>`;
}

export function wireAiRouteStepEvents(container) {
  if (!container) return;
  container.querySelectorAll("[data-route-step]").forEach((row) => {
    row.onmouseenter = () => {
      const nid = Number(row.dataset.routeStep);
      if (state.aiRouteFocusId !== nid) {
        state.aiRouteFocusId = nid;
        if ($("view-passives")?.classList.contains("active")) drawTreeCanvas();
      }
    };
  });
  container.querySelectorAll("[data-route-locate]").forEach((btn) => {
    btn.onclick = (e) => {
      e.stopPropagation();
      focusAiRouteStep(btn.dataset.routeLocate);
    };
  });
  container.querySelectorAll("[data-route-focus]").forEach((el) => {
    el.onclick = (e) => {
      if (e.target.closest("button")) return;
      focusAiRouteStep(el.dataset.routeFocus);
    };
  });
  container.querySelectorAll("[data-route-alloc]").forEach((btn) => {
    btn.onclick = async (e) => {
      e.stopPropagation();
      const item = (state.aiPassives || []).find((x) => Number(x.id) === Number(btn.dataset.routeAlloc));
      if (item) await allocateAiRouteStep(item);
    };
  });
}

export function renderTreeAiRouteCard() {
  const card = $("tree-ai-route-card");
  if (!card) return;
  const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
  if (!list.length) {
    card.hidden = true;
    card.innerHTML = "";
    return;
  }
  card.hidden = false;
  const toggleLbl = state.showAiRoute ? tr("ai_route_hide") : tr("ai_route_show");
  card.innerHTML = `<div class="card-head" style="margin-bottom:4px">
    <h3><i class="tree-dot ai" style="margin-right:5px;vertical-align:middle"></i>${esc(tr("ai_route_title"))}</h3>
    <div class="btn-row" style="gap:4px">
      <button type="button" class="btn-ghost small" id="btn-tree-ai-toggle">${esc(toggleLbl)}</button>
      <button type="button" class="btn-ghost small danger" id="btn-tree-ai-clear">×</button>
    </div>
  </div>
  <div class="ai-route-steps">${list.map((it, i) => renderAiStepRowHtml(it, i)).join("")}</div>`;
  const tog = $("btn-tree-ai-toggle");
  if (tog) {
    tog.onclick = () => {
      state.showAiRoute = !state.showAiRoute;
      renderTreeAiRouteCard();
      drawTreeCanvas();
    };
  }
  const clr = $("btn-tree-ai-clear");
  if (clr) {
    clr.onclick = async () => {
      const res = await api().clear_ai_passives();
      if (res?.ok) {
        state.aiPassives = [];
        state.aiRouteFocusId = null;
        renderTreeAiRouteCard();
        renderAiPassivePlan();
        drawTreeCanvas();
      }
    };
  }
  wireAiRouteStepEvents(card);
}

export function renderAiPassivePlan() {
  const link = $("ai-passive-plan");
  if (!link) return;
  const list = Array.isArray(state.aiPassives) ? state.aiPassives : [];
  link.hidden = !list.length;
  if (!list.length) return;
  link.innerHTML = `<i class="tree-dot ai"></i><span>${esc(tr("ai_route_ready"))} (${list.length})</span><b>${esc(tr("ai_route_open_tree"))} →</b>`;
  link.onclick = () => focusAiRouteStep((list.find((x) => !x.allocated) || list[0]).id);
}

export function renderTreeSidebar() {
  renderTreeAiRouteCard();
  const alloc = getAllocatedSet();
  const matches = computeTreeMatches();
  const countEl = $("tree-results-count");
  if (countEl) countEl.textContent = state.treeData ? String(matches.length) : "";
  const listEl = $("tree-search-results");
  if (listEl) {
    if (!matches.length) {
      listEl.innerHTML = `<p class="muted small">${esc(tr("tree_no_results"))}</p>`;
    } else {
      listEl.innerHTML = matches.map((n) => {
        const eff = resolveTreeNode(n);
        const isAlloc = alloc.has(n.id);
        const effAsc = effectiveAscName(n);
        const badgeKind = effAsc ? "ascendancy" : n.kind;
        const badgeTxt = effAsc || n.kind;
        const varSel = eff.variantOptions.length
          ? `<select class="tree-variant-sel" data-var-nid="${n.id}" aria-label="${esc(tr("tree_variant_pick"))}">${!isAlloc || eff.selectedEffectId === null ? `<option value="" selected disabled>${esc(tr("tree_variant_placeholder"))}</option>` : ""}${eff.variantOptions.map((o) => `<option value="${o.effectId}"${isAlloc && o.effectId === eff.selectedEffectId ? " selected" : ""}>${esc(o.label || o.name)}</option>`).join("")}</select>`
          : "";
        return `<div class="tree-node-row${isAlloc ? " is-alloc" : ""}">
          <div class="tree-node-info" data-focus-nid="${n.id}">
            <div class="tree-node-name"><span>${esc(eff.name || `#${n.id}`)}</span><span class="kind-badge ${esc(badgeKind)}">${esc(badgeTxt)}</span></div>
            ${eff.stats.length ? `<div class="tree-node-desc">${esc(eff.stats.slice(0, 2).join(" · "))}</div>` : ""}
            ${varSel}
          </div>
          <button type="button" class="tree-toggle-btn${isAlloc ? " on" : ""}" data-toggle-nid="${n.id}" title="${isAlloc ? "Remove" : "Add"}">${isAlloc ? "✓" : "+"}</button>
        </div>`;
      }).join("");
      listEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
        el.onclick = (e) => {
          if (e.target.closest(".tree-variant-sel")) return;
          focusTreeNode(el.dataset.focusNid);
        };
      });
      listEl.querySelectorAll("[data-toggle-nid]").forEach((el) => {
        el.onclick = () => togglePassiveNode(el.dataset.toggleNid, state.treeAutoPath);
      });
      listEl.querySelectorAll("[data-var-nid]").forEach((sel) => {
        sel.onchange = (e) => {
          e.stopPropagation();
          if (!sel.value) return;
          setPassiveVariant(sel.dataset.varNid, sel.value, state.treeAutoPath);
        };
      });
    }
  }

  const allocNodes = [];
  const varNodes = [];
  let smallCount = 0;
  let jewelCount = 0;
  for (const id of alloc) {
    const n = treeView.nodeMap.get(id);
    if (!n) continue;
    if (n.kind === "keystone" || n.kind === "notable" || n.asc) {
      allocNodes.push(n);
    } else if (n.kind === "jewel") {
      jewelCount++;
    } else if (n.kind === "normal") {
      smallCount++;
    }
    if ((treeView.variantOpts[String(n.id)] || []).length) {
      varNodes.push(n);
    }
  }
  const allocEl = $("tree-allocated-body");
  if (allocEl) {
    if (!alloc.size) {
      allocEl.innerHTML = `<p class="muted small">${esc(tr("tree_none_alloc"))}</p>`;
    } else {
      const chips = [];
      for (const n of allocNodes) {
        const eff = resolveTreeNode(n);
        const cls = n.kind === "keystone" ? "keystone" : n.asc ? "ascendancy" : "notable";
        chips.push(`<span class="chip tree-chip ${cls}" data-focus-nid="${n.id}">${esc(eff.name || `#${n.id}`)} <button type="button" data-rm-nid="${n.id}" title="Remove">×</button></span>`);
      }
      if (jewelCount) chips.push(`<span class="chip">Jewels: ${jewelCount}</span>`);
      if (smallCount) chips.push(`<span class="chip">Small: ${smallCount}</span>`);
      const varPickers = varNodes.map((n) => {
        const eff = resolveTreeNode(n);
        return `<select class="tree-variant-sel" data-alloc-var-nid="${n.id}" aria-label="${esc(eff.name)}">${eff.variantOptions.map((o) => `<option value="${o.effectId}"${o.effectId === eff.selectedEffectId ? " selected" : ""}>${esc(o.label || o.name)}</option>`).join("")}</select>`;
      }).join("");
      allocEl.innerHTML = `<div class="chip-list">${chips.join("")}</div>${varPickers}`;
      allocEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
        el.onclick = (e) => {
          if (e.target.closest("[data-rm-nid]")) return;
          focusTreeNode(el.dataset.focusNid);
        };
      });
      allocEl.querySelectorAll("[data-rm-nid]").forEach((el) => {
        el.onclick = (e) => {
          e.stopPropagation();
          togglePassiveNode(el.dataset.rmNid, false);
        };
      });
      allocEl.querySelectorAll("[data-alloc-var-nid]").forEach((sel) => {
        sel.onchange = () => setPassiveVariant(sel.dataset.allocVarNid, sel.value, state.treeAutoPath);
      });
    }
  }

  const statsEl = $("tree-stats-body");
  if (statsEl) {
    const summaryStats = state.treeSummary?.stats_summary || state.analysis?.tree?.stats_summary || [];
    if (!summaryStats.length) {
      statsEl.innerHTML = `<p class="muted small" style="margin-top:6px">—</p>`;
    } else {
      statsEl.innerHTML = `<ul class="tree-stat-list">${summaryStats.slice(0, 24).map((st) => `<li><span>${esc(st.text)}</span>${st.count > 1 ? `<b>×${st.count}</b>` : ""}</li>`).join("")}</ul>`;
    }
  }

  const nearby = state.treeSummary?.nearby || state.analysis?.tree?.nearby || [];
  treeView.nearbyIds = new Set(nearby.map((x) => Number(x.id)));
  const nearEl = $("tree-nearby-body");
  if (nearEl) {
    if (!nearby.length) {
      nearEl.innerHTML = `<p class="muted small">—</p>`;
    } else {
      nearEl.innerHTML = nearby.slice(0, 18).map((n) => `
        <div class="tree-node-row">
          <div class="tree-node-info" data-focus-nid="${n.id}">
            <div class="tree-node-name"><span>${esc(n.name)}</span><span class="kind-badge notable">${n.dist}</span></div>
            ${n.stats?.length ? `<div class="tree-node-desc">${esc(n.stats.slice(0, 2).join(" · "))}</div>` : ""}
          </div>
          <button type="button" class="tree-toggle-btn" data-add-near="${n.id}" title="Add with path">+</button>
        </div>`).join("");
      nearEl.querySelectorAll("[data-focus-nid]").forEach((el) => {
        el.onclick = () => focusTreeNode(el.dataset.focusNid);
      });
      nearEl.querySelectorAll("[data-add-near]").forEach((el) => {
        el.onclick = () => togglePassiveNode(el.dataset.addNear, true);
      });
    }
  }
}

export function renderPassives() {
  updateTreeNavPill();
  populateTreeClassSelects();
  const { cls: activeCls, asc: activeAsc } = resolveActiveClassAsc();
  if (state.treeData && (!treeView.fitted || (activeAsc && treeView.lastSyncedAsc !== activeAsc))) {
    resizeTreeCanvas();
    if (activeAsc) fitCenterAscendancy();
    else fitTreeView();
    treeView.fitted = true;
    treeView.lastSyncedAsc = activeAsc;
    treeView.lastSyncedCls = activeCls;
  }
  const alloc = getAllocatedSet();
  let keyCnt = 0;
  let notCnt = 0;
  for (const id of alloc) {
    const n = treeView.nodeMap.get(id);
    if (!n) continue;
    if (n.kind === "keystone") keyCnt++;
    else if (n.kind === "notable") notCnt++;
  }
  const hud = $("tree-hud-stats");
  if (hud) {
    const src = state.analysis?.source || "manual";
    const clsLbl = activeAsc && activeCls && activeAsc !== activeCls
      ? `${activeAsc} (${activeCls})`
      : (activeAsc || activeCls || "");
    const pills = [
      `<span class="tree-hud-pill"><b>${alloc.size}</b> ${esc(tr("tree_points"))}</span>`,
      `<span class="tree-hud-pill">Keystones: <b>${keyCnt}</b></span>`,
      `<span class="tree-hud-pill">Notables: <b>${notCnt}</b></span>`,
    ];
    if (clsLbl) pills.push(`<span class="tree-hud-pill">${esc(clsLbl)}</span>`);
    pills.push(`<span class="tree-hud-pill">${esc(tr(`tree_src_${src}`))}</span>`);
    hud.innerHTML = pills.join("");
  }
  renderTreeSidebar();
  drawTreeCanvas();
}

export function wireTreeControls() {
  if (treeView.wired) return;
  treeView.wired = true;
  const canvas = $("tree-canvas");
  if (canvas) {
    canvas.addEventListener("mousedown", (e) => {
      treeView.dragging = true;
      treeView.moved = false;
      treeView.startX = e.clientX;
      treeView.startY = e.clientY;
      canvas.classList.add("dragging");
    });
    window.addEventListener("mousemove", (e) => {
      const rect = canvas.getBoundingClientRect();
      if (treeView.dragging) {
        const dx = e.clientX - treeView.startX;
        const dy = e.clientY - treeView.startY;
        if (Math.hypot(dx, dy) > 3) {
          treeView.moved = true;
          if (treeView.pickerNodeId !== null) closeVariantPicker();
        }
        treeView.tx += dx;
        treeView.ty += dy;
        treeView.startX = e.clientX;
        treeView.startY = e.clientY;
        drawTreeCanvas();
        return;
      }
      if (!$("view-passives")?.classList.contains("active")) return;
      const px = e.clientX - rect.left;
      const py = e.clientY - rect.top;
      if (px < 0 || py < 0 || px > rect.width || py > rect.height) {
        if (treeView.hoverId !== null) {
          treeView.hoverId = null;
          updateHoverPath(null);
          showTreeTooltip(null);
          drawTreeCanvas();
        }
        return;
      }
      const hit = findHitNode(px, py);
      const nextId = hit ? hit.id : null;
      if (nextId !== treeView.hoverId) {
        treeView.hoverId = nextId;
        updateHoverPath(hit);
        drawTreeCanvas();
      }
      showTreeTooltip(hit, px, py);
    });
    window.addEventListener("mouseup", () => {
      if (treeView.dragging) {
        treeView.dragging = false;
        canvas.classList.remove("dragging");
      }
    });
    canvas.addEventListener("mouseleave", () => {
      treeView.hoverId = null;
      updateHoverPath(null);
      showTreeTooltip(null);
      drawTreeCanvas();
    });
    canvas.addEventListener("click", (e) => {
      if (treeView.moved) return;
      const rect = canvas.getBoundingClientRect();
      const px = e.clientX - rect.left;
      const py = e.clientY - rect.top;
      const hit = findHitNode(px, py);
      if (!hit) {
        if (treeView.pickerNodeId !== null) closeVariantPicker();
        return;
      }
      if (nodeHasChoices(hit)) {
        openVariantPicker(hit, px, py);
        return;
      }
      if (treeView.pickerNodeId !== null) closeVariantPicker();
      togglePassiveNode(hit.id, state.treeAutoPath);
    });
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      if (treeView.pickerNodeId !== null) closeVariantPicker();
      const rect = canvas.getBoundingClientRect();
      const px = e.clientX - rect.left;
      const py = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18;
      const nextScale = Math.max(0.010, Math.min(0.90, treeView.scale * factor));
      const ratio = nextScale / treeView.scale;
      treeView.tx = px - (px - treeView.tx) * ratio;
      treeView.ty = py - (py - treeView.ty) * ratio;
      treeView.scale = nextScale;
      drawTreeCanvas();
    }, { passive: false });
  }
  document.addEventListener("mousedown", (e) => {
    if (treeView.pickerNodeId === null) return;
    if (e.target.closest("#tree-variant-popover") || e.target.closest("#tree-canvas")) return;
    closeVariantPicker();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && treeView.pickerNodeId !== null) {
      closeVariantPicker();
    }
  });
  const zoomAtCenter = (factor) => {
    if (treeView.pickerNodeId !== null) closeVariantPicker();
    const c = $("tree-canvas");
    if (!c) return;
    const rect = c.getBoundingClientRect();
    const px = rect.width / 2;
    const py = rect.height / 2;
    const nextScale = Math.max(0.010, Math.min(0.90, treeView.scale * factor));
    const ratio = nextScale / treeView.scale;
    treeView.tx = px - (px - treeView.tx) * ratio;
    treeView.ty = py - (py - treeView.ty) * ratio;
    treeView.scale = nextScale;
    drawTreeCanvas();
  };
  if ($("btn-tree-zin")) $("btn-tree-zin").onclick = () => zoomAtCenter(1.3);
  if ($("btn-tree-zout")) $("btn-tree-zout").onclick = () => zoomAtCenter(1 / 1.3);
  if ($("btn-tree-fit")) $("btn-tree-fit").onclick = () => { closeVariantPicker(); fitTreeView(); };
  if ($("btn-tree-clear")) {
    $("btn-tree-clear").onclick = () => {
      closeVariantPicker();
      if (!getAllocatedSet().size) return;
      if (!window.confirm(tr("tree_confirm_clear"))) return;
      setPassiveNodes([]);
    };
  }
  if ($("tree-search")) {
    $("tree-search").oninput = (e) => {
      state.treeSearch = e.target.value || "";
      renderTreeSidebar();
      drawTreeCanvas();
    };
  }
  document.querySelectorAll("#tree-filter-bar .tree-fbtn").forEach((b) => {
    b.onclick = () => {
      state.treeFilter = b.dataset.tfilter || "all";
      document.querySelectorAll("#tree-filter-bar .tree-fbtn").forEach((x) => x.classList.toggle("active", x === b));
      renderTreeSidebar();
      drawTreeCanvas();
    };
  });
  if ($("tree-autopath")) {
    $("tree-autopath").checked = !!state.treeAutoPath;
    $("tree-autopath").onchange = (e) => {
      state.treeAutoPath = !!e.target.checked;
      updateHoverPath(treeView.hoverId ? treeView.nodeMap.get(treeView.hoverId) : null);
      drawTreeCanvas();
    };
  }
  if ($("tree-class")) {
    $("tree-class").onchange = async () => {
      closeVariantPicker();
      const cls = $("tree-class").value || "";
      treeView.lastSyncedCls = cls;
      treeView.lastSyncedAsc = "";
      await setPassiveNodes(getAllocatedIds(), cls, "");
      if (cls && !getAllocatedSet().size) {
        const hub = findActiveClassStart();
        if (hub) panToCoords(hub.x, hub.y, 0.08);
      }
    };
  }
  if ($("tree-ascendancy")) {
    $("tree-ascendancy").onchange = async () => {
      closeVariantPicker();
      const asc = $("tree-ascendancy").value || "";
      let cls = $("tree-class")?.value || state.analysis?.class_name || "";
      if (asc) {
        const meta = treeView.ascMetaMap.get(asc);
        if (meta?.class_name) cls = meta.class_name;
      }
      treeView.lastSyncedAsc = asc;
      treeView.lastSyncedCls = cls;
      await setPassiveNodes(getAllocatedIds(), cls, asc);
      if (asc) {
        fitCenterAscendancy();
      } else {
        fitTreeView();
      }
    };
  }
  window.addEventListener("resize", () => {
    if ($("view-passives")?.classList.contains("active")) {
      resizeTreeCanvas();
      drawTreeCanvas();
    }
  });
}
