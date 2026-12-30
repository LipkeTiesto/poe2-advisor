// Goals checklist view rendering and wiring.
import { hooks, state } from "../state.js";
import { locSlot, slotLabel, tr } from "../i18n.js";
import { $, api, esc, switchView, toast } from "../api.js";

export function catLabel(cat) {
  return tr("cat_" + (["gear", "skills", "passives", "defences"].includes(cat) ? cat : "other"));
}

export function goalItemHtml(g) {
  return `
    <div class="goal-item ${g.done ? "done" : ""}" data-gid="${esc(g.id)}">
      <input type="checkbox" class="goal-check" data-toggle-gid="${esc(g.id)}" ${g.done ? "checked" : ""} />
      <div class="goal-body">
        <div class="goal-title">${esc(locSlot(g.title, g.slot))}</div>
        <div class="goal-meta">
          <span class="prio-badge prio-${g.priority}">P${g.priority}</span>
          <span class="cat-tag">${esc(catLabel(g.category))}</span>
          ${g.slot ? `<span class="cat-tag">${esc(slotLabel(g.slot))}</span>` : ""}
        </div>
        ${g.details ? `<div class="goal-details">${esc(g.details)}</div>` : ""}
      </div>
      <div class="goal-actions">
        ${g.slot ? `<button class="btn-secondary small" data-trade-slot="${esc(g.slot)}">${esc(tr("go_trade"))}</button>` : ""}
        <button class="btn-ghost small danger" data-del-gid="${esc(g.id)}" title="Delete">×</button>
      </div>
    </div>`;
}

export function wireGoalContainer(container) {
  container.querySelectorAll("[data-toggle-gid]").forEach((cb) => {
    cb.onchange = async () => {
      const res = await api().toggle_goal(cb.dataset.toggleGid);
      if (res.ok) { state.goals = res.goals; hooks.renderGoals(); hooks.renderOverview(); }
    };
  });
  container.querySelectorAll("[data-del-gid]").forEach((b) => {
    b.onclick = async () => {
      const res = await api().delete_goal(b.dataset.delGid);
      if (res.ok) { state.goals = res.goals; hooks.renderGoals(); hooks.renderOverview(); }
    };
  });
  container.querySelectorAll("[data-trade-slot]").forEach((b) => {
    b.onclick = async () => {
      const slot = b.dataset.tradeSlot;
      state.highlightTradeSlot = slot;
      switchView("trade");
      const res = await api().open_goal_trade(slot);
      if (res.ok && res.trade) {
        state.trade = res.trade;
      }
      hooks.renderTrade();
      const hi = document.querySelector(".trade-row.highlight");
      if (hi) hi.scrollIntoView({ behavior: "smooth", block: "center" });
    };
  });
}

export function renderGoals() {
  const all = state.goals || [];
  const active = all.filter((g) => !g.done);
  const done = all.filter((g) => g.done);
  const pill = $("nav-goals-pill");
  if (pill) {
    pill.textContent = `(${active.length})`;
    pill.hidden = active.length === 0;
  }
  const el = $("goals-list");
  if (!el) return;
  if (!all.length) {
    el.innerHTML = `<div class="card"><p class="muted">${esc(tr("goals_empty"))}</p></div>`;
    return;
  }
  el.innerHTML = active.map(goalItemHtml).join("") +
    (done.length ? `<div class="goals-divider">${esc(tr("goals_done_section"))} (${done.length})</div>` + done.map(goalItemHtml).join("") : "");
  wireGoalContainer(el);
}

export function wireGoalsView() {
  $("goal-form").onsubmit = async (e) => {
    e.preventDefault();
    const title = $("goal-title-in").value.trim();
    if (!title) return;
    const res = await api().add_goal(title, $("goal-cat-in").value, Number($("goal-prio-in").value), "", "");
    if (res.ok) {
      $("goal-title-in").value = "";
      state.goals = res.goals;
      renderGoals();
      hooks.renderOverview();
    }
  };
  $("btn-goals-rules").onclick = async () => {
    const res = await api().refresh_goals_from_rules();
    if (res.ok) { state.goals = res.goals; renderGoals(); hooks.renderOverview(); toast(tr("saved"), "ok"); }
    else toast(res.error, "err");
  };
  $("btn-goals-clear-done").onclick = async () => {
    const res = await api().clear_done_goals();
    if (res.ok) { state.goals = res.goals; renderGoals(); hooks.renderOverview(); }
  };
}
