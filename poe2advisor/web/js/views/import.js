// Character import tab: Client.txt scan, manual Ctrl+C capture, screenshots, OAuth, and PoB2 code.
import { GEAR_SLOTS, MANUAL_STAT_KEYS, hooks, resetTreeFit, state } from "../state.js";
import { slotLabel, tr } from "../i18n.js";
import { $, api, esc, toast } from "../api.js";
import { applyImportedCharacter } from "./overview.js";

export function renderClientLog() {
  const stEl = $("client-log-status");
  const listEl = $("client-log-chars");
  if (!stEl || !listEl) return;
  if (!state.detectedClientLog) {
    stEl.textContent = tr("client_log_missing");
    listEl.innerHTML = "";
    return;
  }
  const locked = state.manual?.name ? ` · ${tr("client_log_locked")} ${state.manual.name}` : "";
  stEl.textContent = `${tr("client_log_found")} ${state.detectedClientLog}${locked}`;
  const chars = state.recentClientChars || [];
  listEl.innerHTML = chars.map((c) => {
    const isCur = state.manual?.name && state.manual.name.toLowerCase() === c.name.toLowerCase();
    const clsLbl = c.ascendancy && c.class_name
      ? `${c.ascendancy} (${c.class_name})`
      : (c.ascendancy || c.class_name || "");
    const rawCls = c.raw_class || c.ascendancy || c.class_name || "";
    return `<button class="chip ${isCur ? "active" : ""}" data-clog-name="${esc(c.name)}" data-clog-cls="${esc(rawCls)}" data-clog-lvl="${c.level}">
      <b>${esc(c.name)}</b> <span class="muted">${esc(clsLbl)} · Lv ${c.level}</span>
    </button>`;
  }).join("");
  listEl.querySelectorAll("[data-clog-name]").forEach((b) => {
    b.onclick = async () => {
      const res = await api().apply_client_character(b.dataset.clogName, b.dataset.clogCls, Number(b.dataset.clogLvl));
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        resetTreeFit();
        hooks.renderAll();
        toast(`✓ ${b.dataset.clogName} (Lv ${b.dataset.clogLvl})`, "ok");
      }
    };
  });
}

export function renderManual() {
  const m = state.manual || { items: {}, stats: {}, skills: [], gear_count: 0, gear_total: 10 };
  $("toggle-capture").checked = !!state.captureMode;
  $("nav-capture-pill").hidden = !state.captureMode;
  $("gear-count").textContent = `${m.gear_count || 0} / ${m.gear_total || 10}`;

  const blockedMap = state.analysis?.blocked_slots || {};
  const swapEquipped = ["Weapon 1 Swap", "Weapon 2 Swap"].filter((s) => (m.items || {})[s]);
  const displaySlots = [...GEAR_SLOTS, ...swapEquipped];
  $("manual-slots").innerHTML = displaySlots.map((slot) => {
    const it = (m.items || {})[slot];
    const bReason = !it && blockedMap[slot];
    if (bReason) {
      return `<div class="slot-chip blocked" title="${esc(bReason)}">
        <span class="slot-chip-name muted"><b>${esc(slotLabel(slot))}:</b> ${esc(tr("blocked"))}</span>
      </div>`;
    }
    return `<div class="slot-chip ${it ? "filled" : ""}">
      <span class="slot-chip-name ${it ? `rarity-${it.rarity}` : "muted"}"><b>${esc(slotLabel(slot))}:</b> ${it ? esc(it.title) : "—"}</span>
      ${it ? `<button data-rm-slot="${esc(slot)}" title="Remove">×</button>` : ""}
    </div>`;
  }).join("");
  $("manual-slots").querySelectorAll("button[data-rm-slot]").forEach((b) => {
    b.onclick = async () => {
      const res = await api().remove_manual_item(b.dataset.rmSlot);
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; hooks.renderAll(); }
    };
  });

  $("m-name").value = m.name || "";
  $("m-class").value = m.class_name || "";
  if ($("m-ascendancy")) $("m-ascendancy").value = m.ascendancy || "";
  $("m-level").value = m.level || 1;
  MANUAL_STAT_KEYS.forEach((k) => {
    const inp = $(`m-${k}`);
    if (inp) inp.value = (m.stats || {})[k] ?? "";
  });

  const skills = m.skills || [];
  $("manual-skills-card").hidden = skills.length === 0;
  $("manual-skills-list").innerHTML = skills.map((sk, idx) => `
    <span class="chip"><b>${esc(sk.active || "?")}</b> L${sk.level || 1}${sk.supports?.length ? ` <span class="muted">· ${esc(sk.supports.join(", "))}</span>` : ""}
      <button data-rm-sk="${idx}">×</button>
    </span>`).join("");
  $("manual-skills-list").querySelectorAll("button[data-rm-sk]").forEach((b) => {
    b.onclick = async () => {
      const res = await api().remove_manual_skill(Number(b.dataset.rmSk));
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; hooks.renderAll(); }
    };
  });
}

export function renderOAuth() {
  const s = state.settings;
  if (!s) return;
  $("oauth-client-id").value = s.oauth_client_id || "";
  $("oauth-email").value = s.oauth_contact_email || "";
  const pill = $("oauth-state-pill");
  pill.textContent = s.oauth_signed_in ? tr("oauth_connected") : tr("oauth_disconnected");
  pill.className = `status-pill ${s.oauth_signed_in ? "ok" : ""}`;
  $("oauth-email-tpl").textContent = state.oauthEmailTpl || "";
}

export function fillOAuthChars(chars) {
  const wrap = $("oauth-chars-wrap");
  const sel = $("oauth-chars");
  if (!chars.length) { wrap.hidden = true; return; }
  wrap.hidden = false;
  sel.innerHTML = chars.map((c) => `<option value="${esc(c.name)}">${esc(c.name)} — Lv ${c.level} ${esc(c.class)} (${esc(c.league)})</option>`).join("");
}

export async function handleScreenshotDataUrl(dataUrl) {
  $("btn-shot-clip").disabled = true;
  $("shot-status").textContent = tr("ai_thinking");
  try {
    const res = await api().import_screenshot_data_url(dataUrl);
    if (res.ok) {
      const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
      const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
      state.manual = res.manual;
      state.analysis = res.analysis;
      if (res.profiles) state.profiles = res.profiles;
      if (
        prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
        || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
      ) {
        resetTreeFit();
      }
      hooks.renderAll();
      $("shot-status").textContent = `${tr("shot_updated")} ${(res.updated || []).join(", ")}`;
      toast(tr("saved"), "ok");
    } else {
      $("shot-status").textContent = res.error;
      toast(res.error, "err");
    }
  } finally {
    $("btn-shot-clip").disabled = false;
  }
}

export function wireImportView() {
  $("btn-scan-log").onclick = async () => {
    const res = await api().scan_client_log();
    if (res.ok) {
      state.detectedClientLog = res.path || "";
      state.recentClientChars = res.characters || [];
      if (res.synced) {
        if (res.manual) state.manual = res.manual;
        if (res.analysis) state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        resetTreeFit();
        hooks.renderAll();
      } else {
        renderClientLog();
      }
      toast(res.path ? `${tr("chars_found")} ${res.characters.length}` : tr("client_log_missing"), res.path ? "ok" : "err");
    }
  };

  $("toggle-capture").onchange = async (e) => {
    const res = await api().set_capture_mode(e.target.checked);
    state.captureMode = res.capture_mode;
    $("nav-capture-pill").hidden = !state.captureMode;
  };
  $("btn-paste-item").onclick = async () => {
    const res = await api().paste_manual_item("", null);
    if (res.ok) {
      state.manual = res.manual;
      state.analysis = res.analysis;
      hooks.renderAll();
      toast(`✓ ${slotLabel(res.slot)}: ${res.title}`, "ok");
    } else toast(res.error, "err");
  };
  $("btn-clear-manual").onclick = async () => {
    const res = await api().clear_manual();
    if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; hooks.renderAll(); }
  };
  $("btn-save-meta").onclick = async () => {
    const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
    const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
    const stats = {};
    MANUAL_STAT_KEYS.forEach((k) => {
      const inp = $(`m-${k}`);
      if (inp) stats[k] = inp.value;
    });
    const res = await api().update_manual_meta({
      name: $("m-name").value,
      class_name: $("m-class").value,
      ascendancy: $("m-ascendancy") ? $("m-ascendancy").value : "",
      level: Number($("m-level").value) || 1,
      stats,
    });
    if (res.ok) {
      state.manual = res.manual;
      state.analysis = res.analysis;
      if (res.profiles) state.profiles = res.profiles;
      if (
        prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
        || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
      ) {
        resetTreeFit();
      }
      hooks.renderAll();
      toast(tr("saved"), "ok");
    }
  };

  $("btn-shot-clip").onclick = async () => {
    $("btn-shot-clip").disabled = true;
    $("shot-status").textContent = tr("ai_thinking");
    try {
      const res = await api().import_screenshot_clipboard();
      if (res.ok) {
        const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
        const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
        state.manual = res.manual;
        state.analysis = res.analysis;
        if (res.profiles) state.profiles = res.profiles;
        if (
          prevCls !== (state.analysis?.class_name || state.manual?.class_name || "")
          || prevAsc !== (state.analysis?.ascendancy || state.manual?.ascendancy || "")
        ) {
          resetTreeFit();
        }
        hooks.renderAll();
        $("shot-status").textContent = `${tr("shot_updated")} ${(res.updated || []).join(", ")}`;
        toast(tr("saved"), "ok");
      } else {
        $("shot-status").textContent = res.error;
        toast(res.error, "err");
      }
    } finally {
      $("btn-shot-clip").disabled = false;
    }
  };
  $("shot-file").onchange = (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    const reader = new FileReader();
    reader.onload = () => handleScreenshotDataUrl(reader.result);
    reader.readAsDataURL(f);
  };
  document.addEventListener("paste", (e) => {
    if (!$("view-import").classList.contains("active")) return;
    const items = e.clipboardData?.items || [];
    for (const it of items) {
      if (it.type.startsWith("image/")) {
        const blob = it.getAsFile();
        const reader = new FileReader();
        reader.onload = () => handleScreenshotDataUrl(reader.result);
        reader.readAsDataURL(blob);
        e.preventDefault();
        return;
      }
    }
  });

  $("btn-save-oauth").onclick = async () => {
    const res = await api().save_settings({
      oauth_client_id: $("oauth-client-id").value,
      oauth_contact_email: $("oauth-email").value,
    });
    if (res.ok) {
      state.settings = res.settings;
      state.oauthEmailTpl = res.oauth_email_template;
      renderOAuth();
      toast(tr("saved"), "ok");
    }
  };
  $("btn-oauth-login").onclick = async () => {
    await api().save_settings({
      oauth_client_id: $("oauth-client-id").value,
      oauth_contact_email: $("oauth-email").value,
    });
    $("btn-oauth-login").disabled = true;
    $("oauth-status").textContent = tr("oauth_waiting");
    await api().oauth_login();
  };
  $("btn-oauth-refresh").onclick = async () => {
    const res = await api().oauth_list_characters();
    if (res.ok) fillOAuthChars(res.characters || []);
    else toast(res.error, "err");
  };
  $("btn-oauth-logout").onclick = async () => {
    const res = await api().oauth_logout();
    if (res.ok) { state.settings = res.settings; $("oauth-chars-wrap").hidden = true; renderOAuth(); }
  };
  $("btn-oauth-import").onclick = async () => {
    const name = $("oauth-chars").value;
    if (!name) return;
    const res = await api().oauth_import_character(name);
    if (res.ok) {
      applyImportedCharacter(res);
      toast(name, "ok");
    } else toast(res.error, "err");
  };
  $("btn-copy-email").onclick = async () => {
    await api().copy_text($("oauth-email-tpl").textContent);
    toast(tr("copied"), "ok");
  };

  $("btn-pob-paste").onclick = async () => {
    let txt = "";
    try {
      const res = await api().get_clipboard_text();
      if (res?.ok && res.text) txt = res.text;
    } catch (_) {}
    if (!txt) {
      try { txt = await navigator.clipboard.readText(); } catch (_) {}
    }
    if (txt) $("pob-code").value = txt;
  };
  $("btn-pob-import").onclick = async () => {
    const res = await api().import_pob($("pob-code").value);
    if (res.ok) {
      applyImportedCharacter(res);
      toast("PoB2 OK", "ok");
    } else toast(res.error, "err");
  };
}
