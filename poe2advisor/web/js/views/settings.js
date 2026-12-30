// Settings modal, hotkeys recorder, overlay customization, updater box, backup & diagnostics.
import { hooks, resetTreeFit, state } from "../state.js";
import { tr } from "../i18n.js";
import { $, api, esc, toast } from "../api.js";
import { renderMd, wireMdLinks } from "../markdown.js";
import { closeVariantPicker, ensureTreeLoaded } from "../tree_canvas.js";

let draftKeys = {};
let draftModels = {};
let curModalProvider = "gemini";

export function renderUpdatePill() {
  const btn = $("btn-update-pill");
  if (!btn) return;
  if (state.settings?.is_store_package) {
    btn.hidden = true;
    renderUpdateBox();
    return;
  }
  const u = state.updateInfo;
  if (u && u.available && u.latest) {
    btn.textContent = `↑ ${u.latest}`;
    btn.title = `${tr("update_available")}: ${u.latest}`;
    btn.hidden = false;
  } else {
    btn.hidden = true;
  }
  renderUpdateBox();
}

export function renderUpdateBox() {
  const verEl = $("s-cur-ver");
  if (verEl && state.settings?.version) {
    verEl.textContent = "v" + state.settings.version;
  }
  const statusEl = $("s-update-status");
  const notesEl = $("s-update-notes");
  const progEl = $("s-update-progress");
  const fillEl = $("s-update-progress-fill");
  const chkBtn = $("btn-check-updates");
  const instBtn = $("btn-install-update");
  const openBtn = $("btn-open-release");
  if (!statusEl || !chkBtn || !instBtn || !openBtn) return;

  if (state.settings?.is_store_package) {
    chkBtn.hidden = true;
    instBtn.hidden = true;
    openBtn.hidden = true;
    if (notesEl) notesEl.hidden = true;
    if (progEl) progEl.hidden = true;
    statusEl.textContent = tr("s_update_store_managed");
    return;
  }
  chkBtn.hidden = false;

  const u = state.updateInfo;
  const p = state.updateProgress;
  const hasUpdate = !!(u && u.available && u.latest);
  const busy = !!p;

  chkBtn.disabled = !!state.updateChecking || busy;
  instBtn.hidden = !hasUpdate;
  instBtn.disabled = busy;
  openBtn.hidden = !(u && u.url);

  if (p) {
    if (p.stage === "launching") {
      statusEl.textContent = tr("s_update_launching");
    } else {
      const pct = Math.max(0, Math.min(100, Number(p.percent || 0)));
      statusEl.textContent = `${tr("s_update_downloading")} ${pct}%`;
    }
    if (progEl) progEl.hidden = false;
    if (fillEl) fillEl.style.width = `${Math.max(0, Math.min(100, Number(p.percent || 0)))}%`;
  } else {
    if (progEl) progEl.hidden = true;
    if (fillEl) fillEl.style.width = "0%";
    if (state.updateChecking) {
      statusEl.textContent = tr("s_checking_updates");
    } else if (state.updateError) {
      statusEl.textContent = `✕ ${state.updateError}`;
    } else if (hasUpdate) {
      statusEl.textContent = `${tr("s_update_found")}: ${u.latest}`;
    } else if (u && u.latest) {
      statusEl.textContent = `✓ ${tr("s_up_to_date")} (${u.latest})`;
    } else {
      statusEl.textContent = "";
    }
  }

  if (notesEl) {
    const notes = hasUpdate && u.notes ? String(u.notes).trim() : "";
    notesEl.innerHTML = renderMd(notes);
    wireMdLinks(notesEl);
    notesEl.hidden = !notes;
  }
}

export function eventToHotkey(e) {
  const code = e.code || "";
  const ignoreCodes = new Set(["ControlLeft", "ControlRight", "ShiftLeft", "ShiftRight", "AltLeft", "AltRight", "MetaLeft", "MetaRight"]);
  if (ignoreCodes.has(code)) return { action: "ignore" };
  if (code === "Escape") return { action: "blur" };
  const hasMod = !!(e.ctrlKey || e.altKey || e.shiftKey || e.metaKey);
  if (!hasMod && (code === "Backspace" || code === "Delete")) return { action: "clear" };

  const special = {
    Space: "Space", Tab: "Tab", Insert: "Insert", Delete: "Delete",
    Home: "Home", End: "End", PageUp: "PageUp", PageDown: "PageDown",
    ArrowUp: "Up", ArrowDown: "Down", ArrowLeft: "Left", ArrowRight: "Right",
    Backquote: "`", Minus: "-", Equal: "=", BracketLeft: "[", BracketRight: "]",
    Semicolon: ";", Quote: "'", Comma: ",", Period: ".", Slash: "/", Backslash: "\\",
  };
  let keyName = "";
  if (/^Key([A-Z])$/.test(code)) {
    keyName = code.slice(3);
  } else if (/^Digit([0-9])$/.test(code)) {
    keyName = code.slice(5);
  } else if (/^Numpad([0-9])$/.test(code)) {
    keyName = "Numpad" + code.slice(6);
  } else if (/^F([1-9]|1[0-2])$/.test(code)) {
    keyName = code;
  } else if (special[code]) {
    keyName = special[code];
  } else {
    return { action: "invalid" };
  }

  const isFn = /^F([1-9]|1[0-2])$/.test(keyName);
  if (!hasMod && !isFn) return { action: "need_mod" };

  const parts = [];
  if (e.ctrlKey) parts.push("Ctrl");
  if (e.altKey) parts.push("Alt");
  if (e.shiftKey) parts.push("Shift");
  if (e.metaKey) parts.push("Win");
  parts.push(keyName);
  return { action: "set", value: parts.join("+") };
}

export function renderHotkeyStatus(elId, st, hkValue) {
  const el = $(elId);
  if (!el) return;
  el.className = "hk-status";
  if (!hkValue) {
    el.textContent = tr("s_hk_disabled");
    return;
  }
  if (st === "registered") {
    el.textContent = tr("s_hk_registered");
    el.classList.add("ok");
  } else if (st === "conflict") {
    el.textContent = tr("s_hk_conflict");
    el.classList.add("warn");
  } else if (st === "invalid") {
    el.textContent = tr("s_hk_invalid");
    el.classList.add("warn");
  } else if (st === "unsupported") {
    el.textContent = tr("s_hk_unsupported");
  } else if (st === "disabled") {
    el.textContent = tr("s_hk_disabled");
  } else {
    el.textContent = "";
  }
}

export function updateOverlayLabels() {
  if ($("s-toast-duration") && $("s-toast-duration-val")) {
    $("s-toast-duration-val").textContent = `${Number($("s-toast-duration").value || 8)}s`;
  }
  if ($("s-toast-scale") && $("s-toast-scale-val")) {
    $("s-toast-scale-val").textContent = `${Number($("s-toast-scale").value || 100)}%`;
  }
  if ($("s-toast-opacity") && $("s-toast-opacity-val")) {
    $("s-toast-opacity-val").textContent = `${Number($("s-toast-opacity").value || 95)}%`;
  }
}

export function wireHotkeyInput(inputId, clearBtnId, statusId) {
  const inp = $(inputId);
  if (inp) {
    inp.addEventListener("keydown", (e) => {
      const res = eventToHotkey(e);
      if (res.action === "ignore") return;
      e.preventDefault();
      e.stopPropagation();
      if (res.action === "blur") {
        inp.blur();
      } else if (res.action === "clear") {
        inp.value = "";
        renderHotkeyStatus(statusId, "disabled", "");
      } else if (res.action === "set") {
        inp.value = res.value;
        const stEl = $(statusId);
        if (stEl) { stEl.className = "hk-status"; stEl.textContent = ""; }
      } else if (res.action === "need_mod") {
        toast(tr("s_hk_need_mod"), "err");
      } else {
        toast(tr("s_hk_invalid"), "err");
      }
    });
  }
  const clr = $(clearBtnId);
  if (clr && inp) {
    clr.onclick = () => {
      inp.value = "";
      renderHotkeyStatus(statusId, "disabled", "");
    };
  }
}

export function openSettings() {
  const s = state.settings;
  draftKeys = {};
  draftModels = { ...(s.models || {}) };
  curModalProvider = s.provider || "gemini";
  $("s-lang").value = s.language || "uk";
  const ps = $("s-provider");
  ps.innerHTML = (s.providers || []).map((p) => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("");
  ps.value = curModalProvider;
  loadProviderFields();
  $("s-ollama").value = s.ollama_url || "http://localhost:11434";
  $("s-watch").checked = !!s.watch_clipboard;
  $("s-popup").checked = !!s.show_popup;
  if ($("s-auto-price")) $("s-auto-price").checked = !!s.auto_price_check;
  $("s-watch-log").checked = s.watch_client_log !== false;
  $("s-log-path").value = s.client_log_path || "";
  $("s-log-path").placeholder = state.detectedClientLog || "A:\\SteamLibrary\\...\\Path of Exile 2\\logs\\Client.txt";
  if ($("s-minimize-tray")) $("s-minimize-tray").checked = s.minimize_to_tray !== false;
  if ($("s-start-windows")) $("s-start-windows").checked = !!s.start_with_windows;
  if ($("s-start-windows-row")) $("s-start-windows-row").hidden = !!s.is_store_package;
  if ($("s-store-startup-row")) $("s-store-startup-row").hidden = !s.is_store_package;
  if ($("s-hk-window")) $("s-hk-window").value = s.hotkey_toggle_window || "";
  if ($("s-hk-overlay")) $("s-hk-overlay").value = s.hotkey_toggle_overlay || "";
  if ($("s-hk-esc")) $("s-hk-esc").checked = s.hotkey_dismiss_esc !== false;
  renderHotkeyStatus("s-hk-window-status", s.hotkey_status?.toggle_window, s.hotkey_toggle_window);
  renderHotkeyStatus("s-hk-overlay-status", s.hotkey_status?.toggle_overlay, s.hotkey_toggle_overlay);
  if ($("s-toast-placement")) $("s-toast-placement").value = s.toast_placement || "cursor";
  if ($("s-toast-duration")) $("s-toast-duration").value = Math.round(Number(s.toast_duration_sec || 8));
  if ($("s-toast-scale")) $("s-toast-scale").value = Math.round(Number(s.toast_font_scale || 1) * 100);
  if ($("s-toast-opacity")) $("s-toast-opacity").value = Math.round(Number(s.toast_opacity || 0.95) * 100);
  updateOverlayLabels();
  $("s-test-out").textContent = "";
  renderUpdateBox();
  $("settings-modal").hidden = false;
}

export function loadProviderFields() {
  const isOllama = curModalProvider === "ollama";
  const draft = draftKeys[curModalProvider];
  const configured = !!state.settings?.api_keys_configured?.[curModalProvider];
  const masked = state.settings?.api_keys_masked?.[curModalProvider] || "";
  const keyIn = $("s-key");
  keyIn.value = typeof draft === "string" ? draft : "";
  keyIn.disabled = isOllama;
  if (isOllama) {
    keyIn.placeholder = "";
  } else if (draft === null) {
    keyIn.placeholder = tr("key_cleared");
  } else if (configured && masked) {
    keyIn.placeholder = `${tr("key_saved_ph")} ${masked}`;
  } else {
    keyIn.placeholder = tr("key_ph");
  }
  const clearBtn = $("btn-clear-key");
  if (clearBtn) clearBtn.disabled = isOllama || (!configured && !draft);
  $("s-model").value = draftModels[curModalProvider] || state.settings.default_models[curModalProvider] || "";
}

export function storeProviderFields() {
  const val = $("s-key").value.trim();
  if (val) {
    draftKeys[curModalProvider] = val;
  } else if (draftKeys[curModalProvider] !== null) {
    delete draftKeys[curModalProvider];
  }
  draftModels[curModalProvider] = $("s-model").value.trim();
}

function applyRestoredProfileState(res) {
  state.profiles = res.profiles || [];
  state.activeProfileId = res.active_profile_id;
  state.manual = res.manual;
  state.analysis = res.analysis;
  state.goals = res.goals || [];
  state.chat = res.chat || [];
  state.aiPassives = Array.isArray(res.ai_passives) ? res.ai_passives : [];
  state.aiRouteFocusId = null;
  state.trade = res.trade || [];
  state.priceCheck = null;
  state.priceCheckLoading = false;
  state.selectedSlot = null;
  state.treeSummary = null;
  resetTreeFit();
  closeVariantPicker();
  const pobEl = $("pob-code");
  if (pobEl) {
    pobEl.value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
  }
  hooks.renderAll();
  if ($("view-passives")?.classList.contains("active")) ensureTreeLoaded(true);
}

export function wireSettingsView() {
  $("btn-update-pill").onclick = () => {
    openSettings();
    const box = $("update-box");
    if (box) box.scrollIntoView({ behavior: "smooth", block: "nearest" });
  };
  $("btn-check-updates").onclick = async () => {
    if (state.updateChecking || state.updateProgress) return;
    state.updateChecking = true;
    state.updateError = "";
    renderUpdateBox();
    try {
      const res = await api().check_updates();
      if (res?.ok) {
        state.updateInfo = res.update_info || null;
        renderUpdatePill();
        const u = state.updateInfo;
        if (u?.available) toast(`${tr("s_update_found")}: ${u.latest}`, "ok");
        else toast(tr("s_up_to_date"), "ok");
      } else {
        state.updateError = res?.error || "Update check failed";
        toast(state.updateError, "err");
      }
    } catch (e) {
      state.updateError = String(e || "Update check failed");
      toast(state.updateError, "err");
    } finally {
      state.updateChecking = false;
      renderUpdateBox();
    }
  };
  $("btn-install-update").onclick = async () => {
    if (state.updateProgress) return;
    state.updateError = "";
    state.updateProgress = { stage: "downloading", percent: 0 };
    renderUpdateBox();
    try {
      const res = await api().install_update();
      if (!res?.ok) {
        state.updateProgress = null;
        state.updateError = res?.error || "Update failed";
        toast(state.updateError, "err");
        renderUpdateBox();
      } else if (res.opened_browser) {
        state.updateProgress = null;
        toast(tr("s_update_opened_browser"), "ok");
        renderUpdateBox();
      }
    } catch (e) {
      state.updateProgress = null;
      state.updateError = String(e || "Update failed");
      toast(state.updateError, "err");
      renderUpdateBox();
    }
  };
  if ($("btn-open-startup-settings")) {
    $("btn-open-startup-settings").onclick = async () => {
      await api().open_startup_settings();
    };
  }
  $("btn-open-release").onclick = () => {
    if (state.updateInfo?.url) api().open_url(state.updateInfo.url);
  };

  $("btn-open-settings").onclick = openSettings;
  $("btn-close-settings").onclick = () => { $("settings-modal").hidden = true; };
  $("btn-cancel-settings").onclick = () => { $("settings-modal").hidden = true; };
  $("settings-modal").onclick = (e) => {
    if (e.target === $("settings-modal")) $("settings-modal").hidden = true;
  };
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("settings-modal").hidden) {
      if (document.activeElement?.classList?.contains("hotkey-input")) return;
      $("settings-modal").hidden = true;
    }
  });
  wireHotkeyInput("s-hk-window", "btn-hk-window-clear", "s-hk-window-status");
  wireHotkeyInput("s-hk-overlay", "btn-hk-overlay-clear", "s-hk-overlay-status");
  ["s-toast-duration", "s-toast-scale", "s-toast-opacity"].forEach((id) => {
    const el = $(id);
    if (el) el.addEventListener("input", updateOverlayLabels);
  });
  if ($("btn-preview-overlay")) {
    $("btn-preview-overlay").onclick = async () => {
      const res = await api().preview_toast({
        duration_sec: Number($("s-toast-duration")?.value || 8),
        placement: $("s-toast-placement")?.value || "cursor",
        font_scale: Number($("s-toast-scale")?.value || 100) / 100,
        opacity: Number($("s-toast-opacity")?.value || 95) / 100,
      });
      if (!res?.ok) toast(res?.error || "Preview failed", "err");
    };
  }
  if ($("btn-open-logs")) {
    $("btn-open-logs").onclick = async () => {
      const res = await api().open_logs_folder();
      if (res?.ok) toast(tr("logs_opened"), "ok");
      else toast(res?.error || "Failed to open logs folder", "err");
    };
  }
  if ($("btn-export-profile")) {
    $("btn-export-profile").onclick = async () => {
      const res = await api().export_profile_json("");
      if (res?.cancelled) return;
      if (res?.ok) toast(`${tr("backup_exported")}: ${res.profile_name || ""}`, "ok");
      else toast(res?.error || "Export failed", "err");
    };
  }
  if ($("btn-export-backup")) {
    $("btn-export-backup").onclick = async () => {
      const res = await api().export_profiles_zip("");
      if (res?.cancelled) return;
      if (res?.ok) toast(`${tr("backup_exported")}: ${res.count || 0}`, "ok");
      else toast(res?.error || "Backup failed", "err");
    };
  }
  if ($("btn-import-backup")) {
    $("btn-import-backup").onclick = async () => {
      const res = await api().import_profiles_file("");
      if (res?.cancelled) return;
      if (res?.ok) {
        applyRestoredProfileState(res);
        toast(`${tr("backup_imported")}: ${res.count || 1}`, "ok");
      } else {
        toast(res?.error || "Import failed", "err");
      }
    };
  }
  $("btn-clear-key").onclick = () => {
    draftKeys[curModalProvider] = null;
    $("s-key").value = "";
    $("s-key").placeholder = tr("key_cleared");
    $("btn-clear-key").disabled = true;
  };
  $("s-provider").onchange = () => {
    storeProviderFields();
    curModalProvider = $("s-provider").value;
    loadProviderFields();
  };
  $("btn-models-refresh").onclick = async () => {
    storeProviderFields();
    const res = await api().list_models(curModalProvider, draftKeys[curModalProvider] || "", $("s-ollama").value);
    if (res.ok) {
      $("s-model-list").innerHTML = res.models.map((m) => `<option value="${esc(m)}">`).join("");
      const cur = $("s-model").value.trim();
      if (res.models.length && (!cur || !res.models.includes(cur))) {
        const pick =
          res.models.find((m) => m === "gemini-3.5-flash-lite") ||
          res.models.find((m) => m === "gpt-6-luna") ||
          res.models.find((m) => m === "claude-sonnet-5-6") ||
          res.models.find((m) => m.includes("flash")) ||
          res.models.find((m) => m.includes("sonnet")) ||
          res.models.find((m) => m.includes("luna")) ||
          res.models[0];
        $("s-model").value = pick;
        draftModels[curModalProvider] = pick;
      }
      toast(`${tr("models_loaded")} ${res.models.length}`, "ok");
    } else {
      toast(res.error, "err");
    }
  };
  $("btn-test-llm").onclick = async () => {
    storeProviderFields();
    $("s-test-out").textContent = tr("testing");
    const res = await api().test_llm(curModalProvider, draftKeys[curModalProvider] || "", draftModels[curModalProvider] || "", $("s-ollama").value);
    $("s-test-out").textContent = res.ok ? `✓ ${res.reply}` : `✕ ${res.error}`;
  };
  $("btn-save-settings").onclick = async () => {
    storeProviderFields();
    const res = await api().save_settings({
      language: $("s-lang").value,
      provider: curModalProvider,
      api_keys: draftKeys,
      models: draftModels,
      ollama_url: $("s-ollama").value,
      watch_clipboard: $("s-watch").checked,
      show_popup: $("s-popup").checked,
      auto_price_check: $("s-auto-price") ? $("s-auto-price").checked : false,
      watch_client_log: $("s-watch-log").checked,
      client_log_path: $("s-log-path").value,
      minimize_to_tray: $("s-minimize-tray") ? $("s-minimize-tray").checked : true,
      start_with_windows: $("s-start-windows") ? $("s-start-windows").checked : false,
      hotkey_toggle_window: $("s-hk-window") ? $("s-hk-window").value : "",
      hotkey_toggle_overlay: $("s-hk-overlay") ? $("s-hk-overlay").value : "",
      hotkey_dismiss_esc: $("s-hk-esc") ? $("s-hk-esc").checked : true,
      toast_placement: $("s-toast-placement") ? $("s-toast-placement").value : "cursor",
      toast_duration_sec: $("s-toast-duration") ? Number($("s-toast-duration").value) : 8,
      toast_font_scale: $("s-toast-scale") ? Number($("s-toast-scale").value) / 100 : 1,
      toast_opacity: $("s-toast-opacity") ? Number($("s-toast-opacity").value) / 100 : 0.95,
    });
    if (res?.ok) {
      state.settings = res.settings;
      state.analysis = res.analysis;
      state.detectedClientLog = res.detected_client_log || "";
      $("settings-modal").hidden = true;
      hooks.renderAll();
      toast(tr("saved"), "ok");
    } else {
      toast(res?.error || "Failed to save settings", "err");
    }
  };
}
