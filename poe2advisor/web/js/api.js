// DOM helpers, formatting, icons, toast notifications, navigation, and pywebview API accessor.
import { hooks } from "./state.js";
import { tr } from "./i18n.js";

export const $ = (id) => document.getElementById(id);
export const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
export const api = () => window.pywebview.api;
export const itemName = (it) => it?.name || it?.title || "";
export const sectionHead = (title, note = "") => `<div class="section-head"><h2>${esc(title)}</h2>${note}</div>`;

export const ICONS = {
  "Weapon 1": '<path d="M18 4l2 2-9 9-2-2 9-9z"/><path d="M7 13l4 4M4 20l4-4"/>',
  "Helmet": '<path d="M5 13a7 7 0 0 1 14 0v5H5v-5z"/><path d="M9 13h6"/>',
  "Body Armour": '<path d="M8 4l4 2 4-2 4 3-2 4v9H6v-9L4 7l4-3z"/>',
  "Gloves": '<path d="M8 12V6a1.5 1.5 0 0 1 3 0v4m0-4.5a1.5 1.5 0 0 1 3 0V11m0-4a1.5 1.5 0 0 1 3 0v8a5 5 0 0 1-5 5H9a4 4 0 0 1-4-4v-3a1.5 1.5 0 0 1 3 0"/>',
  "Boots": '<path d="M7 4h6v8l5 2.5V19H5v-3l2-1.5V4z"/><path d="M7 7.5h6"/>',
  "Amulet": '<path d="M7 4c0 4 2.2 7 5 7s5-3 5-7"/><path d="M12 11l4 4.5-4 4.5-4-4.5z"/>',
  "Ring 1": '<circle cx="12" cy="14" r="6"/><path d="M12 4l3 3-3 2-3-2z"/>',
  "Belt": '<rect x="3" y="9" width="18" height="6" rx="2"/><rect x="9" y="8" width="6" height="8" rx="1"/>',
  Life: '<path d="M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z"/>',
  "Energy Shield": '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z"/>',
  Mana: '<path d="M12 3.5S6 10.2 6 14.5a6 6 0 0 0 12 0c0-4.3-6-11-6-11z"/>',
  Spirit: '<path d="M12 3l2.8 6 6.2.8-4.5 4.2 1.1 6.2-5.6-3-5.6 3L7.5 14 3 9.8 9.2 9z"/>',
  DPS: '<path d="M14.5 4.5l5 5M4 20l5-5M15 4l5 5-9.5 9.5-5-5z"/>',
  EHP: '<path d="M12 3l7 3v6c0 4.5-3 7.5-7 9-4-1.5-7-4.5-7-9V6l7-3z"/><path d="M9 12l2 2 4-4"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.8-3.8"/>',
  check: '<path d="M20 6L9 17l-5-5"/>',
  chevron: '<path d="M6 9l6 6 6-6"/>',
  warn: '<path d="M12 9v4M12 17h.01M10.3 3.9L2.8 17a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
};
ICONS["Weapon 2"] = ICONS["Weapon 1 Swap"] = ICONS["Weapon 2 Swap"] = ICONS["Weapon 1"];
ICONS.skill_gem = ICONS.support_gem = ICONS.uncut_gem = ICONS.jewel = '<path d="M7 4h10l4 6-9 10L3 10l4-6z"/><path d="M3 10h18M9 10l3 10 3-10"/>';
ICONS.waystone = ICONS.tablet = '<path d="M9 5L4 7v12l5-2 6 2 5-2V5l-5 2-6-2z"/><path d="M9 5v12M15 7v12"/>';
ICONS.flask = ICONS.charm = '<path d="M10 3h4M11 3v5l-4 7a4 4 0 0 0 3.5 6h3a4 4 0 0 0 3.5-6l-4-7V3"/><path d="M8 14h8"/>';
ICONS["Ring 2"] = ICONS["Ring 1"];
export const ITEM_ICON = '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M4 7.5l8 4.5 8-4.5M12 12v9"/>';
export const icon = (k) => `<svg class="ico" aria-hidden="true" viewBox="0 0 24 24">${ICONS[k] || ITEM_ICON}</svg>`;

export function toast(msg, kind = "ok") {
  const el = $("app-toast");
  el.textContent = msg;
  el.className = `app-toast ${kind}`;
  el.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { el.hidden = true; }, 3200);
}

export function switchView(name) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
  if (name === "passives") {
    hooks.ensureTreeLoaded();
    requestAnimationFrame(() => {
      hooks.resizeTreeCanvas();
      hooks.drawTreeCanvas();
    });
  } else {
    hooks.closeVariantPicker();
    if (name === "ai") {
      hooks.renderAiPassivePlan();
    }
  }
}

export function switchImportTab(name) {
  document.querySelectorAll("#import-tabs .seg").forEach((b) => b.classList.toggle("active", b.dataset.itab === name));
  document.querySelectorAll(".itab").forEach((t) => t.classList.toggle("active", t.id === `itab-${name}`));
}

export function fmtNum(v) {
  if (v === undefined || v === null || Number.isNaN(v)) return "—";
  return Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
}

export function fmtStatVal(v) {
  if (v === undefined || v === null) return "0";
  const n = Number(v);
  if (Number.isNaN(n)) return esc(v);
  return Number.isInteger(n) ? String(n) : String(Math.round(n * 100) / 100);
}

export const tradeBtn = (slot) => (slot ? `<button class="btn-secondary small" data-trade-slot="${esc(slot)}">${icon("search")}${esc(tr("find_trade"))}</button>` : "");
