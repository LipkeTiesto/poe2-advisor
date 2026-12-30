// Ctrl+C item comparison, loot history, interactive Price Check, and compare AI view.
import { hooks, state } from "../state.js";
import { slotLabel, tr } from "../i18n.js";
import { $, api, esc, fmtStatVal, icon, itemName, sectionHead, toast } from "../api.js";
import { renderMd, wireMdLinks } from "../markdown.js";
import { resCard } from "./overview.js";

export function showComparison(c) {
  state.compare = c;
  state.compareAi = "";
  state.compareAiThinking = false;
  state.compareAiStreaming = "";
  state.compareAiRetryText = "";
  state.priceCheck = null;
  state.priceCheckLoading = !!c?.auto_price_check;
  state.pcFloor = 0.8;
  state.pcSelected = null;
  if (c?.history) state.compareHistory = c.history;
  renderCompare();
}

export function renderCompareHistory() {
  const el = $("compare-history");
  const items = state.compareHistory || [];
  el.innerHTML = items.length ? `<section class="card history-card">${sectionHead(tr("cmp_history"), `<span class="note">${items.length}</span>`)}
    <div class="history-list" style="--rows:${items.length}">${items.map((h) => `
      <button type="button" class="history-row${h.active ? " active" : ""}" data-history-id="${Number(h.id)}">
        <span class="history-icon">${icon(h.slot || h.category)}</span>
        <span class="history-name"><b class="rarity-${esc(h.rarity || "Normal")}">${esc(h.name)}</b>
          <small class="vt-${esc(h.verdict)}">${esc(h.verdict === "noslot" ? h.verdict_text : tr(`vt_${h.verdict}`))}</small></span>
        ${h.price ? `<span class="history-price">${esc(h.price)}</span>` : ""}
      </button>`).join("")}</div></section>` : "";
  el.querySelectorAll("[data-history-id]").forEach((b) => {
    b.onclick = async () => {
      const res = await api().open_history_item(Number(b.dataset.historyId));
      if (res.ok) showComparison(res.comparison);
      else toast(res.error, "err");
    };
  });
}

export function renderCompare() {
  renderCompareHistory();
  const c = state.compare;
  const a = state.analysis;
  const worn = !!c?.current?.text && c.current.text === c.new?.text;
  $("btn-cmp-price").disabled = !c?.new || !!state.priceCheckLoading;
  $("btn-cmp-ai").disabled = !c?.new || !!state.compareAiThinking;
  $("btn-cmp-ai").hidden = !!state.compareAiThinking;
  $("btn-cmp-ai-stop").hidden = !state.compareAiThinking;
  const eqBtn = $("btn-cmp-equip");
  eqBtn.hidden = !c?.slot || worn || ["noslot", "blocked", "unid"].includes(c.verdict);
  if (!eqBtn.hidden) eqBtn.querySelector("span").textContent = `${tr("equip_slot")} (${slotLabel(c.slot)})`;

  const ai = $("compare-ai");
  const aiText = state.compareAiThinking ? state.compareAiStreaming : state.compareAi;
  ai.innerHTML = aiText
    ? `<section class="card md">${sectionHead("AI")}${renderMd(aiText)}${state.compareAiThinking ? '<span class="streaming-cursor"></span>' : ""}</section>`
    : state.compareAiThinking ? `<div class="card muted">${esc(state.compareAiRetryText || tr("compare_ai_thinking"))}</div>` : "";
  wireMdLinks(ai);

  if (!c) {
    $("compare-head").innerHTML = `<span class="tile">${icon("search")}</span><span class="finding-label">Ctrl+C</span>`;
    $("compare-title").textContent = tr("compare_empty");
    $("compare-body").innerHTML = "";
    $("compare-side").innerHTML = a ? resCard(a, tr("res_short")) : "";
    return;
  }
  const scored = ["up", "up_unmet", "side", "down"].includes(c.verdict);
  const paired = !!c.current && !worn && (scored || ["check_unique", "mismatch"].includes(c.verdict));
  const rarity = (it) => `rarity-${esc(it?.rarity || "Normal")}`;
  const span = (it) => `<span class="${rarity(it)}">${esc(itemName(it))}</span>`;
  // gems, currency etc. have no slot: the backend names the category instead of a verdict
  const verdict = worn ? tr("compare_cur") : c.verdict === "noslot" ? c.verdict_text : tr(`vt_${c.verdict}`);
  const verdictIcon = worn || c.verdict === "up" ? icon("check") : c.verdict === "up_unmet" ? icon("warn") : "";
  $("compare-head").innerHTML = `<span class="tile ${rarity(c.new)}">${icon(c.slot || c.category)}</span>
    <span class="verdict"><b class="vt-${worn ? "up" : esc(c.verdict)}">${verdictIcon}${esc(verdict)}</b>${c.slot ? `<small>${esc(slotLabel(c.slot))}</small>` : ""}</span>`;
  $("compare-title").innerHTML = (paired
    ? esc(tr("hl_replace")).replace("{a}", () => span(c.new)).replace("{b}", () => span(c.current))
    : span(c.new)) + (scored || c.verdict === "noslot" ? "" : `<p class="note">${esc(c.verdict_text)}</p>`);

  const about = [["cmp_what", c.what_it_is], ["cmp_where", c.where_to_use]].filter(([, text]) => text && !worn);
  const notes = worn ? [] : (c.notes || []).filter(Boolean);
  const diff = worn ? [] : c.diff || [];
  const col = (label, it) => `<th class="num"><small>${esc(label)}</small>${it ? `${span(it)}${it.base && it.base !== itemName(it) ? `<small>${esc(it.base)}</small>` : ""}` : `<span class="muted">${esc(tr("empty_slot"))}</span>`}</th>`;
  const texts = [c.new, paired ? c.current : null].filter((it) => it?.text);
  $("compare-body").innerHTML = `
    ${about.length || notes.length ? `<section class="card explain-card">
      ${about.map(([key, text]) => `<div class="${key}"><small>${esc(tr(key))}</small><p>${esc(text)}</p></div>`).join("")}
      ${notes.length ? `<div><small>${esc(tr("cmp_notes"))}</small><ul class="issue-list">${notes.map((n) => `<li><i class="dot sev2"></i>${esc(n)}</li>`).join("")}</ul></div>` : ""}
    </section>` : ""}
    ${diff.length ? `<section class="card"><table class="compare-table">
      <thead><tr><th><small>${esc(tr("stat"))}</small></th>${col(tr("compare_new"), c.new)}${col(tr("compare_cur"), c.current)}<th class="num"><small>${esc(tr("compare_diff"))}</small></th></tr></thead>
      <tbody>${diff.map((d) => `<tr><td>${esc(d.label)}</td><td class="num">${fmtStatVal(d.new)}</td><td class="num worn">${fmtStatVal(d.cur)}</td><td class="num ${d.delta > 0 ? "pos" : d.delta < 0 ? "neg" : "muted"}">${d.delta > 0 ? "+" : ""}${fmtStatVal(d.delta)}</td></tr>`).join("")}</tbody>
    </table></section>` : ""}
    ${texts.length ? `<div class="${texts.length > 1 ? "grid-2" : "slot"}">${texts.map((it) => `<details class="item-card"><summary><span>${span(it)}<small>${esc(tr("full_text"))}</small></span>${icon("chevron")}</summary><pre class="item-text">${esc(it.text)}</pre></details>`).join("")}</div>` : ""}`.trim();

  const pc = state.priceCheck;
  let price = "";
  let activeIds = new Set();
  if (state.priceCheckLoading) {
    price = `<section class="card price-card muted">${esc(tr("price_checking"))}</section>`;
  } else if (pc) {
    const metaBadges = [];
    if (pc.source === "economy") {
      metaBadges.push(`<span class="pc-badge eco">${esc(tr("pc_source_eco"))}${pc.economy_source ? ` · ${esc(pc.economy_source)}` : ""}</span>`);
    } else if (pc.source === "trade") {
      metaBadges.push(`<span class="pc-badge">${esc(tr("pc_source_trade"))}</span>`);
    }
    if (pc.listing_age && pc.listing_age !== "cached") {
      metaBadges.push(`<span class="pc-badge">${esc(tr("pc_age"))} ${esc(pc.listing_age)}</span>`);
    }
    if (Number(pc.trimmed_count) > 0) {
      metaBadges.push(`<span class="pc-badge">${esc(tr("pc_trimmed"))} ${Number(pc.trimmed_count)}</span>`);
    }
    const opts = Array.isArray(pc.filter_options) ? pc.filter_options : [];
    if (opts.length) {
      activeIds = new Set(state.pcSelected !== null ? state.pcSelected : opts.filter((f) => f.enabled).map((f) => f.id));
    }
    const controlsHtml = opts.length ? `
      <div class="pc-controls">
        <div class="pc-row">
          <span class="btn-row" style="gap:6px">
            <small class="muted">${esc(tr("pc_floor"))}</small>
            <span class="pc-floor-seg">
              ${[0.7, 0.8, 0.9].map((fv) => `<button type="button" class="pc-floor-btn${Math.abs(Number(state.pcFloor || 0.8) - fv) < 0.01 ? " active" : ""}" data-pc-floor="${fv}">${Math.round(fv * 100)}%</button>`).join("")}
            </span>
          </span>
          <button type="button" class="btn-secondary small" id="btn-pc-rerun">${esc(tr("pc_recheck"))}</button>
        </div>
        <div class="pc-filter-list">
          ${opts.map((f) => {
            const on = activeIds.has(f.id);
            return `<label class="pc-filter-chip${on ? " on" : ""}"><input type="checkbox" data-pc-fid="${esc(f.id)}" ${on ? "checked" : ""} /><span>${esc(f.label)}</span></label>`;
          }).join("")}
        </div>
      </div>` : "";
    price = `<section class="card price-card">
      ${sectionHead(tr("price_title"), `<span class="note">${esc(pc.league || "")}</span>`)}
      ${metaBadges.length ? `<div class="pc-meta">${metaBadges.join("")}</div>` : ""}
      <div class="price-main"><b>${esc(pc.price_text || "—")}</b><span class="note">${pc.total ?? 0} ${esc(tr("price_listings"))}</span></div>
      ${pc.filters_used?.length ? `<small class="muted">${esc(tr("price_filters"))}</small><div class="price-chips">${pc.filters_used.map((f) => `<span class="pill">${esc(f)}</span>`).join("")}</div>` : ""}
      ${controlsHtml}
      <button class="btn-secondary small" ${pc.url ? `data-pc-url="${esc(pc.url)}"` : "disabled"}>${icon("search")}${esc(tr("open_trade"))}</button>
    </section>`;
  }
  const side = $("compare-side");
  // gear: resistances after the swap come first; anything else: the price does
  const res = a ? resCard(a, tr(paired ? "res_after" : "res_short"), paired ? c.res_after : null) : "";
  side.innerHTML = c.slot ? res + price : price + res;
  side.querySelectorAll("button[data-pc-url]").forEach((b) => {
    b.onclick = () => api().open_url(b.dataset.pcUrl);
  });
  side.querySelectorAll("button[data-pc-floor]").forEach((b) => {
    b.onclick = () => {
      state.pcFloor = Number(b.dataset.pcFloor) || 0.8;
      renderCompare();
    };
  });
  side.querySelectorAll("input[data-pc-fid]").forEach((cb) => {
    cb.onchange = () => {
      const fid = cb.dataset.pcFid;
      const next = new Set(activeIds);
      if (cb.checked) next.add(fid); else next.delete(fid);
      state.pcSelected = Array.from(next);
      cb.closest(".pc-filter-chip")?.classList.toggle("on", cb.checked);
    };
  });
  const rerunBtn = $("btn-pc-rerun");
  if (rerunBtn) {
    rerunBtn.onclick = async () => {
      if (!state.compare?.new || state.priceCheckLoading) return;
      const selected = Array.from(side.querySelectorAll("input[data-pc-fid]:checked")).map((cb) => cb.dataset.pcFid);
      state.pcSelected = selected;
      state.priceCheckLoading = true;
      renderCompare();
      const res = await api().price_check_custom(Number(state.pcFloor || 0.8), selected);
      if (!res?.ok) {
        state.priceCheckLoading = false;
        renderCompare();
        toast(res?.error || "Price check failed", "err");
      }
    };
  }
}

export function wireCompareView() {
  $("btn-cmp-clip").onclick = async () => {
    const res = await api().compare_clipboard();
    if (res.ok) showComparison(res.comparison);
    else toast(res.error, "err");
  };
  $("btn-cmp-equip").onclick = async () => {
    const res = await api().equip_last_compare();
    if (res.ok) {
      state.manual = res.manual;
      state.analysis = res.analysis;
      if (res.profiles) state.profiles = res.profiles;
      if (res.comparison) {
        state.compare = res.comparison;
        state.compareHistory = res.comparison.history || [];
      }
      state.priceCheck = null;
      state.priceCheckLoading = false;
      hooks.renderAll();
      toast(`${tr("equipped_ok")}: ${slotLabel(res.slot)}`, "ok");
    } else {
      toast(res.error, "err");
    }
  };
  $("btn-cmp-price").onclick = async () => {
    if (!state.compare?.new || state.priceCheckLoading) return;
    state.priceCheckLoading = true;
    renderCompare();
    const res = await api().price_check_last();
    if (!res.ok) {
      state.priceCheckLoading = false;
      renderCompare();
      toast(res.error, "err");
    }
  };
  $("btn-cmp-ai").onclick = async () => {
    if (state.compareAiThinking) return;
    state.compareAiThinking = true;
    state.compareAiStreaming = "";
    state.compareAiRetryText = "";
    renderCompare();
    const res = await api().ask_ai_compare();
    if (!res.ok) {
      state.compareAiThinking = false;
      state.compareAiStreaming = "";
      state.compareAiRetryText = "";
      renderCompare();
      toast(res.error, "err");
    }
  };
  $("btn-cmp-ai-stop").onclick = async () => {
    await api().cancel_ai("compare");
  };
}
