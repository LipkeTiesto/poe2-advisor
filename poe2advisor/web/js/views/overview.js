// Overview dashboard, badge, profile switcher, leagues selector, and imported character helper.
import { GEAR_SLOTS, hooks, resetTreeFit, state } from "../state.js";
import { fill, locSlot, slotLabel, tr } from "../i18n.js";
import { $, api, esc, fmtNum, icon, itemName, sectionHead, switchImportTab, switchView, tradeBtn } from "../api.js";
import { closeVariantPicker, updateTreeNavPill } from "../tree_canvas.js";
import { wireGoalContainer } from "./goals.js";

export function renderBadge() {
  const a = state.analysis;
  const badge = $("char-badge");
  const who = a?.name || a?.ascendancy || a?.class_name || "Exile";
  const caps = who.match(/\p{Lu}/gu) || [];
  $("badge-avatar").textContent = a ? (caps.length > 1 ? caps.slice(0, 2).join("") : who.slice(0, 2).toUpperCase()) : "?";
  if (!a) {
    badge.classList.add("empty");
    $("badge-title").textContent = tr("no_char");
    $("badge-meta").textContent = tr("no_char_hint");
    return;
  }
  badge.classList.remove("empty");
  const srcLabel = { manual: "Ctrl+C", oauth: "OAuth", pob: "PoB2" }[a.source] || a.source;
  const cls = a.ascendancy || a.class_name || "Exile";
  badge.title = srcLabel;
  if (a.name) {
    $("badge-title").textContent = a.name;
    $("badge-meta").textContent = `${cls} · ${tr("level")} ${a.level}`;
  } else {
    $("badge-title").textContent = cls;
    $("badge-meta").textContent = `${tr("level")} ${a.level}`;
  }
}

export function applyImportedCharacter(res) {
  state.analysis = res.analysis;
  if (res.profiles) state.profiles = res.profiles;
  state.chat = res.chat || [];
  state.aiPassives = res.ai_passives || [];
  state.trade = res.trade || [];
  state.aiRouteFocusId = null;
  state.aiError = null;
  state.aiStreamingText = "";
  state.treeSummary = null;
  resetTreeFit();
  closeVariantPicker();
  hooks.renderAll();
  switchView("overview");
}

export function renderProfiles() {
  const sel = $("profile-select");
  const delBtn = $("btn-profile-del");
  if (!sel) return;
  const list = state.profiles || [];
  if (!list.length) {
    sel.innerHTML = `<option value="default">${esc(tr("profile_default"))}</option>`;
    if (delBtn) delBtn.disabled = true;
    return;
  }
  sel.innerHTML = list.map((p) => {
    const label = p.name
      ? `${p.name} (Lv ${p.level || 1})`
      : `${p.class_name || tr("profile_default")} (Lv ${p.level || 1})`;
    return `<option value="${esc(p.id)}">${esc(label)}</option>`;
  }).join("");
  sel.value = state.activeProfileId || list[0].id;
  if (delBtn) delBtn.disabled = list.length <= 1;
}

export const RES = [["fire_res", "Fire"], ["cold_res", "Cold"], ["lightning_res", "Lightning"], ["chaos_res", "Chaos"]];
const pctText = (v) => `${v < 0 ? "−" : ""}${Math.abs(Math.round(v))}%`;

export function headline(a) {
  const weak = a.slots.find((s) => s.weakest)?.slot || "";
  const lower = (x) => slotLabel(x).toLowerCase();
  const i = a.issues[0];
  if (!i) return { label: weak ? fill("hl_next", { slot: lower(weak) }) : "", strong: tr("no_issues"), slot: weak };
  const out = { label: weak ? fill("hl_weakest", { slot: lower(weak) }) : "", strong: locSlot(i.text, i.params.slot), rest: "", slot: weak };
  if (i.key === "res_uncapped") {
    const capOf = (k) => a.res_caps?.[k] ?? 75;
    const [k, name] = RES.slice(0, 3).reduce((m, r) => ((capOf(r[0]) - (a.res[r[0]] ?? 0)) > (capOf(m[0]) - (a.res[m[0]] ?? 0)) ? r : m));
    const cap = capOf(k);
    out.strong = `${name} Resistance ${pctText(a.res[k])}`;
    out.rest = fill("hl_missing", { n: Math.round(cap - a.res[k]), cap: Math.round(cap) });
  } else if (i.key === "low_pool") {
    out.strong = `Life + ES ${fmtNum(a.pool)}`;
    out.rest = fill("hl_pool", { lv: a.level, n: fmtNum(a.pool_target) });
  } else if (i.key === "empty_slot" || i.key === "low_rarity") {
    out.label = slotLabel(i.params.slot);
    out.slot = i.params.slot;
  }
  return out;
}

export function resCard(a, title, after) {
  const capOf = (k) => a.res_caps?.[k] ?? 75;
  const eleCaps = RES.slice(0, 3).map(([k]) => Math.round(capOf(k)));
  const minCap = Math.min(...eleCaps);
  const maxCap = Math.max(...eleCaps);
  const capNote = minCap === 75 && maxCap === 75
    ? tr("cap")
    : fill("cap_dyn", { cap: minCap === maxCap ? `${maxCap}%` : `${minCap}–${maxCap}%` });
  const w = (v, cap) => Math.max(0, Math.min(100, (v / (cap || 75)) * 100));
  return `<section class="card">${sectionHead(title, `<span class="note">${esc(capNote)}</span>`)}
    <div class="res-list">${RES.filter(([k]) => !(k === "chaos_res" && a.ci)).map(([k, name]) => {
      const cap = capOf(k);
      const cur = a.res[k] ?? 0;
      const to = after?.[k] ?? cur;
      const val = to === cur ? pctText(cur) : `<span class="old">${pctText(cur)} →</span> <span class="${to > cur ? "pos" : "neg"}">${pctText(to)}</span>`;
      const base = Math.min(w(cur, cap), w(to, cap));
      const label = cap !== 75 ? `${name} Resistance (${Math.round(cap)}%)` : `${name} Resistance`;
      return `<div>
        <div class="res-head"><span>${esc(label)}</span><b class="${to === cur && cur < 0 ? "neg" : ""}">${val}</b></div>
        <div class="res-track"><i class="${cur >= cap && to >= cap ? "capped" : ""}" style="width:${base}%"></i>${to === cur ? "" : `<i class="${to > cur ? "gain" : "loss"}" style="width:${Math.max(w(cur, cap), w(to, cap)) - base}%"></i>`}</div>
      </div>`;
    }).join("")}</div></section>`;
}

export function renderOverview() {
  const el = $("view-overview");
  const a = state.analysis;
  updateTreeNavPill();
  if (!a) {
    el.innerHTML = `
      <div class="empty-state">
        <h2>${esc(tr("welcome_title"))}</h2>
        <p class="muted">${esc(tr("welcome_sub"))}</p>
        <div class="step-cards">
          <button class="step-card" data-jump="manual"><b>${esc(tr("w_manual_t"))}</b><span>${esc(tr("w_manual_d"))}</span></button>
          <button class="step-card" data-jump="oauth"><b>${esc(tr("w_oauth_t"))}</b><span>${esc(tr("w_oauth_d"))}</span></button>
          <button class="step-card" data-jump="pob"><b>${esc(tr("w_pob_t"))}</b><span>${esc(tr("w_pob_d"))}</span></button>
        </div>
      </div>`;
    el.querySelectorAll(".step-card").forEach((c) => {
      c.onclick = () => { switchView("import"); switchImportTab(c.dataset.jump); };
    });
    return;
  }
  const top = headline(a);
  const goals = (state.goals || []).filter((g) => !g.done).slice(0, 3);
  const hasSwap = Array.isArray(a.weapon_swap) && a.weapon_swap.length > 0;
  if (!hasSwap) state.weaponSet = 1;
  let slots = [...a.slots].sort((x, y) => GEAR_SLOTS.indexOf(x.slot) - GEAR_SLOTS.indexOf(y.slot));
  if (hasSwap && state.weaponSet === 2) {
    const swapMap = new Map(a.weapon_swap.map((s) => [s.slot, s]));
    const replaced = [];
    const w1s = swapMap.get("Weapon 1 Swap");
    const w2s = swapMap.get("Weapon 2 Swap");
    if (w1s) replaced.push(w1s);
    if (w2s) replaced.push(w2s);
    slots = [...replaced, ...slots.filter((s) => s.slot !== "Weapon 1" && s.slot !== "Weapon 2")];
  }
  const topRarity = a.slots.find((s) => s.slot === top.slot)?.item?.rarity;
  const st = a.stats || {};
  const stats = [["Life", st.Life], ["Energy Shield", st.EnergyShield], ["Mana", st.Mana], ["Spirit", st.Spirit], ["DPS", st.CombinedDPS ?? st.TotalDPS ?? st.FullDPS]];
  if (st.TotalEHP) stats.push(["EHP", st.TotalEHP]);
  const treeCount = a.tree?.allocated ?? (a.nodes || []).length;
  const setTabsHtml = hasSwap
    ? `<span class="set-tabs"><button type="button" class="set-tab${state.weaponSet === 1 ? " active" : ""}" data-wset="1">${esc(tr("set_1"))}</button><button type="button" class="set-tab${state.weaponSet === 2 ? " active" : ""}" data-wset="2">${esc(tr("set_2"))}</button></span>`
    : "";

  el.innerHTML = `
    <div class="dashboard">
      <div class="col">
        <section class="card finding">
          ${top.label ? `<div class="finding-top">
            <div class="finding-slot"><span class="tile rarity-${esc(topRarity || "Normal")}">${icon(top.slot)}</span><span class="finding-label">${esc(top.label)}</span></div>
            ${tradeBtn(top.slot)}
          </div>` : ""}
          <h1 class="headline"><strong>${esc(top.strong)}</strong>${esc(top.rest || "")}</h1>
        </section>

        ${goals.length ? `
        <section class="card">
          ${sectionHead(tr("nav_goals"), `<button class="btn-link" id="btn-jump-goals">${esc(tr("goals_all_link"))}</button>`)}
          <div class="goals-list">${goals.map((g) => `
            <div class="goal-row">
              <input type="checkbox" class="goal-check" data-toggle-gid="${esc(g.id)}" aria-label="${esc(locSlot(g.title, g.slot))}" />
              <div class="goal-body">
                <div class="goal-title">${esc(locSlot(g.title, g.slot))}</div>
                ${g.details ? `<div class="goal-details">${esc(g.details)}</div>` : ""}
              </div>
              ${tradeBtn(g.slot)}
            </div>`).join("")}</div>
        </section>` : ""}

        <div class="grid-2 even">
          ${resCard(a, tr("res_short"))}
          <section class="card">${sectionHead(tr("stats_title"))}
            ${stats.map(([l, v]) => `<div class="stat-row"><span>${icon(l)}${l}</span><b>${esc(fmtNum(v))}</b></div>`).join("")}
          </section>
        </div>

        ${a.issues.length > 1 ? `
        <section class="card">${sectionHead(tr("more_issues"))}
          <ul class="issue-list">${a.issues.slice(1).map((i) => `<li><span class="dot sev${i.severity}"></span>${esc(locSlot(i.text, i.params.slot))}</li>`).join("")}</ul>
        </section>` : ""}
      </div>

      <section class="card gear-panel">
        ${sectionHead(tr("gear_title"), `<span class="btn-row" style="gap:8px">${setTabsHtml}<span class="note">${esc(tr("score"))}</span></span>`)}
        <div class="gear-list">${slots.map((s) => {
          const open = s.slot === state.selectedSlot && !!s.item;
          const name = s.blocked_by || itemName(s.item) || tr("empty_slot");
          const rar = s.item && !s.blocked_by ? `rarity-${esc(s.item.rarity)}` : "muted";
          return `<button class="gear-slot${s.weakest ? (a.issues.length ? " weakest" : " weakest calm") : ""}${s.blocked_by ? " blocked" : ""}" data-slot="${esc(s.slot)}" aria-expanded="${open}" title="${esc(s.item?.title || name)}">
              <span class="gear-tile ${rar}">${icon(s.slot)}</span>
              <span class="gear-info"><span class="gear-name ${rar}">${esc(name)}</span><span class="gear-label">${esc(slotLabel(s.slot))}</span></span>
              <span class="gear-score">${s.blocked_by ? `<small>${esc(tr("blocked"))}</small>` : `${s.score == null ? "" : `<b>${esc(Math.round(s.score))}</b>`}${s.weakest ? `<small>${esc(tr("weakest"))}</small>` : ""}`}</span>
            </button>${open ? `<pre class="item-text">${esc(s.item.text)}</pre>` : ""}`;
        }).join("")}</div>
      </section>
    </div>

    ${a.skills.length ? `
    <div class="card">
      <h3>${esc(tr("skills"))}</h3>
      <div class="chip-list">
        ${a.skills.map((g) => {
          const act = g.active.map((x) => `<b>${esc(x.name)}</b> L${x.level}`).join(", ");
          const sup = g.supports.map((x) => esc(x.name)).join(", ");
          return `<span class="chip">${g.is_main ? "★ " : ""}${act}${sup ? ` <span class="muted">· ${sup}</span>` : ""}</span>`;
        }).join("")}
      </div>
    </div>` : ""}

    <div class="card">
      <div class="card-head" style="margin-bottom:${treeCount > 0 ? "6px" : "0"}">
        <h3>${esc(tr("tree_title"))} (${treeCount})</h3>
        <button type="button" class="btn-secondary small" id="btn-jump-passives">${esc(tr("tree_open_btn"))}</button>
      </div>
      ${treeCount > 0 && a.tree ? `
        <p class="muted small">Keystones: ${esc(a.tree.keystones.map((n) => n.name).join(", ") || "—")} · ${a.tree.ascendancy?.length ? `Ascendancy: ${esc(a.tree.ascendancy.map((n) => n.name).join(", "))} · ` : ""}Notables: ${esc(a.tree.notables.map((n) => n.name).join(", ") || "—")}</p>
        ${a.tree.nearby.length ? `<p class="muted small" style="margin-top:6px"><b>${esc(tr("nearby"))}:</b> ${esc(a.tree.nearby.slice(0, 14).map((n) => `${n.name} (${n.dist})`).join(", "))}</p>` : ""}
      ` : `<p class="muted small" style="margin-top:4px">${esc(tr("tree_empty_hint"))}</p>`}
    </div>
  `;
  el.querySelectorAll(".gear-slot").forEach((b) => {
    b.onclick = () => {
      state.selectedSlot = state.selectedSlot === b.dataset.slot ? null : b.dataset.slot;
      renderOverview();
    };
  });
  el.querySelectorAll(".set-tab").forEach((b) => {
    b.onclick = () => {
      state.weaponSet = Number(b.dataset.wset) || 1;
      state.selectedSlot = null;
      renderOverview();
    };
  });
  const jg = $("btn-jump-goals");
  if (jg) jg.onclick = () => switchView("goals");
  const jp = $("btn-jump-passives");
  if (jp) jp.onclick = () => switchView("passives");
  wireGoalContainer(el);
}

export function renderLeagues() {
  const sel = $("league-select");
  const cur = state.settings?.league || sel.value;
  sel.innerHTML = (state.leagues.length ? state.leagues : ["Standard"])
    .map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
  if (cur && state.leagues.includes(cur)) sel.value = cur;
}
