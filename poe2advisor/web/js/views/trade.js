// PoE2 Trade recommendations view.
import { state } from "../state.js";
import { slotLabel, tr } from "../i18n.js";
import { $, api, esc } from "../api.js";

export function renderTrade() {
  const el = $("trade-list");
  if (!state.trade.length) {
    el.innerHTML = `<div class="card"><p class="muted">${esc(tr("trade_empty"))}</p></div>`;
    return;
  }
  const hiSlot = (state.highlightTradeSlot || "").toLowerCase();
  el.innerHTML = state.trade.map((r) => {
    const isHi = hiSlot && String(r.slot || "").toLowerCase() === hiSlot;
    return `
    <div class="trade-row${isHi ? " highlight" : ""}" data-slot="${esc(r.slot)}">
      <div class="trade-slot">${esc(slotLabel(r.slot))}</div>
      <div class="trade-what">${esc(r.what)}</div>
      <div class="muted" style="text-align:center">${r.total ?? "…"}</div>
      <div class="trade-price">${esc(r.price)}</div>
      <div class="trade-src">${esc(r.source)}</div>
      <button class="btn-secondary small" ${r.url ? `data-url="${esc(r.url)}"` : "disabled"}>${esc(tr("trade_open"))}</button>
    </div>`;
  }).join("");
  el.querySelectorAll("button[data-url]").forEach((b) => {
    b.onclick = () => api().open_url(b.dataset.url);
  });
}

export function wireTradeView() {}
