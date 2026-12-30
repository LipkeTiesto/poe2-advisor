// PoE2 Advisor WebView2 ES module entrypoint.
import { hooks, resetTreeFit, state } from "./js/state.js";
import { applyI18n, slotLabel, tr } from "./js/i18n.js";
import { $, api, switchImportTab, switchView, toast } from "./js/api.js";
import {
  closeVariantPicker,
  drawTreeCanvas,
  ensureTreeLoaded,
  resizeTreeCanvas,
  updateTreeNavPill,
} from "./js/tree_canvas.js";
import { renderGoals, wireGoalsView } from "./js/views/goals.js";
import {
  applyImportedCharacter,
  renderBadge,
  renderLeagues,
  renderOverview,
  renderProfiles,
} from "./js/views/overview.js";
import {
  fillOAuthChars,
  renderClientLog,
  renderManual,
  renderOAuth,
  wireImportView,
} from "./js/views/import.js";
import {
  renderAiPassivePlan,
  renderPassives,
  renderTreeAiRouteCard,
  renderTreeSidebar,
  wireTreeControls,
} from "./js/views/passives.js";
import { renderChat, wireAiView } from "./js/views/ai.js";
import { renderTrade, wireTradeView } from "./js/views/trade.js";
import {
  renderCompare,
  renderCompareHistory,
  showComparison,
  wireCompareView,
} from "./js/views/compare.js";
import {
  renderHotkeyStatus,
  renderUpdateBox,
  renderUpdatePill,
  wireSettingsView,
} from "./js/views/settings.js";

function renderAll() {
  applyI18n();
  if (state.settings?.version && $("app-ver")) {
    $("app-ver").textContent = "v" + state.settings.version;
  }
  renderUpdatePill();
  renderProfiles();
  renderBadge();
  renderGoals();
  updateTreeNavPill();
  renderOverview();
  renderManual();
  renderClientLog();
  renderOAuth();
  renderChat();
  renderTrade();
  renderCompare();
  renderLeagues();
  if ($("view-passives")?.classList.contains("active")) {
    renderPassives();
  }
  if (state.settings) {
    $("budget-input").value = state.settings.budget_amount ?? 10;
    $("currency-select").value = state.settings.budget_currency || "exalted";
  }
}

// Register cross-view hooks so leaf modules never import circularly.
Object.assign(hooks, {
  renderAll,
  renderOverview,
  renderGoals,
  renderManual,
  renderPassives,
  renderChat,
  renderTrade,
  renderCompare,
  renderBadge,
  renderProfiles,
  renderLeagues,
  renderUpdatePill,
  renderUpdateBox,
  renderTreeSidebar,
  renderTreeAiRouteCard,
  renderAiPassivePlan,
  applyImportedCharacter,
  switchView,
  ensureTreeLoaded,
  resizeTreeCanvas,
  drawTreeCanvas,
  closeVariantPicker,
});

// Events pushed from Python backend (explicitly attached to window because ES modules are scoped).
function handleAppEvent(ev) {
  const { type, data } = ev || {};
  if (type === "leagues") {
    state.leagues = data.leagues || [];
    if (state.settings) state.settings.league = data.selected;
    renderLeagues();
  } else if (type === "manual_captured") {
    state.manual = data.manual;
    state.analysis = data.analysis;
    if (data.profiles) state.profiles = data.profiles;
    renderProfiles();
    renderBadge();
    renderManual();
    renderOverview();
    toast(`✓ ${slotLabel(data.slot)}: ${data.title}`, "ok");
  } else if (type === "clipboard_compare") {
    showComparison(data);
  } else if (type === "compare_history") {
    state.compareHistory = data || [];
    renderCompareHistory();
  } else if (type === "price_check_done") {
    if (data?.compare_seq && state.compare?.compare_seq && data.compare_seq !== state.compare.compare_seq) {
      return;
    }
    state.priceCheckLoading = false;
    state.priceCheck = data || null;
    state.pcFloor = Number(data?.floor || 0.8);
    state.pcSelected = Array.isArray(data?.filter_options)
      ? data.filter_options.filter((f) => f.enabled).map((f) => f.id)
      : null;
    renderCompare();
  } else if (type === "profiles_update") {
    if (data?.profiles) state.profiles = data.profiles;
    if (data?.active_profile_id) state.activeProfileId = data.active_profile_id;
    renderProfiles();
  } else if (type === "update_available") {
    state.updateInfo = data || null;
    state.updateError = "";
    renderUpdatePill();
  } else if (type === "update_progress") {
    state.updateProgress = data || null;
    state.updateError = "";
    renderUpdateBox();
  } else if (type === "update_ready") {
    state.updateProgress = { stage: "launching", percent: 100 };
    state.updateError = "";
    renderUpdateBox();
    toast(tr("s_update_launching"), "ok");
  } else if (type === "update_error") {
    state.updateProgress = null;
    state.updateError = data?.error || "Update failed";
    renderUpdateBox();
    toast(state.updateError, "err");
  } else if (type === "trade_update") {
    state.trade = data || [];
    renderTrade();
  } else if (type === "goals_update") {
    state.goals = data || [];
    renderGoals();
    renderOverview();
  } else if (type === "level_up") {
    const prevCls = state.analysis?.class_name || state.manual?.class_name || "";
    const prevAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
    state.manual = data.manual;
    if (data.analysis) state.analysis = data.analysis;
    if (data.profiles) state.profiles = data.profiles;
    const nextCls = state.analysis?.class_name || state.manual?.class_name || "";
    const nextAsc = state.analysis?.ascendancy || state.manual?.ascendancy || "";
    if (prevCls !== nextCls || prevAsc !== nextAsc) {
      resetTreeFit();
    }
    renderProfiles();
    renderBadge();
    renderManual();
    renderClientLog();
    renderOverview();
    if ($("view-passives")?.classList.contains("active")) renderPassives();
    toast(`↑ ${data.name}: Lv ${data.level}`, "ok");
  } else if (type === "ai_chunk") {
    state.aiThinking = true;
    state.aiStreamingText = data?.text || "";
    renderChat();
  } else if (type === "ai_retry") {
    state.aiStreamingText = "";
    state.aiRetryText = `${tr("ai_retry_status")} ${data.attempt}/${data.total}…`;
    $("status-text").textContent = state.aiRetryText;
    renderChat();
  } else if (type === "ai_done") {
    state.aiThinking = false;
    state.aiStreamingText = "";
    state.aiRetryText = "";
    state.aiError = null;
    state.chat = data.full_chat || [{ role: "assistant", content: data.markdown }];
    if (Array.isArray(data?.ai_passives)) state.aiPassives = data.ai_passives;
    state.aiRouteFocusId = null;
    $("status-text").textContent = "";
    $("btn-analyze").disabled = false;
    renderChat();
    renderTreeAiRouteCard();
    switchView("ai");
  } else if (type === "chat_done") {
    state.aiThinking = false;
    state.aiStreamingText = "";
    state.aiRetryText = "";
    state.aiError = null;
    state.chat = data.full_chat || [];
    if (Array.isArray(data?.ai_passives)) state.aiPassives = data.ai_passives;
    $("status-text").textContent = "";
    renderChat();
    renderTreeAiRouteCard();
  } else if (type === "ai_cancelled") {
    state.aiThinking = false;
    state.aiStreamingText = "";
    state.aiRetryText = "";
    state.aiError = null;
    if (Array.isArray(data?.full_chat)) state.chat = data.full_chat;
    $("status-text").textContent = "";
    $("btn-analyze").disabled = false;
    renderChat();
    toast(tr("ai_cancelled"), "ok");
  } else if (type === "ai_error") {
    state.aiThinking = false;
    state.aiStreamingText = "";
    state.aiRetryText = "";
    state.aiError = data;
    $("status-text").textContent = "";
    $("btn-analyze").disabled = false;
    renderChat();
    switchView("ai");
    toast(data.error, "err");
  } else if (type === "compare_ai_chunk") {
    state.compareAiThinking = true;
    state.compareAiStreaming = data?.text || "";
    renderCompare();
  } else if (type === "compare_ai_retry") {
    state.compareAiThinking = true;
    state.compareAiStreaming = "";
    state.compareAiRetryText = `${tr("ai_retry_status")} ${data.attempt}/${data.total}…`;
    renderCompare();
  } else if (type === "compare_ai_done") {
    state.compareAiThinking = false;
    state.compareAiStreaming = "";
    state.compareAiRetryText = "";
    state.compareAi = data.markdown;
    renderCompare();
  } else if (type === "compare_ai_cancelled") {
    state.compareAiThinking = false;
    state.compareAiStreaming = "";
    state.compareAiRetryText = "";
    renderCompare();
    toast(tr("ai_cancelled"), "ok");
  } else if (type === "compare_ai_error") {
    state.compareAiThinking = false;
    state.compareAiStreaming = "";
    state.compareAiRetryText = "";
    renderCompare();
    toast(data.error, "err");
  } else if (type === "oauth_done") {
    $("btn-oauth-login").disabled = false;
    if (data.ok) {
      state.settings.oauth_signed_in = true;
      renderOAuth();
      fillOAuthChars(data.characters || []);
      $("oauth-status").textContent = "OK";
      toast(tr("oauth_connected"), "ok");
    } else {
      $("oauth-status").textContent = data.error;
      toast(data.error, "err");
    }
  } else if (type === "settings_updated" && data) {
    state.settings = data;
    if ($("settings-modal") && !$("settings-modal").hidden) {
      if ($("s-watch")) $("s-watch").checked = !!data.watch_clipboard;
      if ($("s-popup")) $("s-popup").checked = !!data.show_popup;
      if ($("s-auto-price")) $("s-auto-price").checked = !!data.auto_price_check;
      renderHotkeyStatus("s-hk-window-status", data.hotkey_status?.toggle_window, data.hotkey_toggle_window);
      renderHotkeyStatus("s-hk-overlay-status", data.hotkey_status?.toggle_overlay, data.hotkey_toggle_overlay);
    }
  } else if (type === "tray_notice" && data?.message) {
    toast(data.message, data.kind === "ok" ? "ok" : "");
  }
}

window.onAppEvent = handleAppEvent;

function applyProfileSwitch(res) {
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
  $("pob-code").value = res.pob_code || (res.active_profile_id === "default" ? state.settings?.last_pob_code || "" : "");
  renderAll();
  if ($("view-passives")?.classList.contains("active")) ensureTreeLoaded(true);
}

function wireShell() {
  $("btn-win-min").onclick = () => api().win_minimize();
  $("btn-win-max").onclick = async () => {
    const res = await api().win_toggle_maximize();
    $("window-shell").classList.toggle("maximized", !!res?.maximized);
  };
  $("btn-win-close").onclick = () => api().win_close();
  $("titlebar").ondblclick = (e) => {
    if (e.target.closest(".titlebar-controls")) return;
    $("btn-win-max").click();
  };

  // Profiles toolbar
  $("profile-select").onchange = async (e) => {
    const res = await api().switch_profile(e.target.value);
    if (res.ok) applyProfileSwitch(res);
    else {
      renderProfiles();
      toast(res.error, "err");
    }
  };
  $("btn-profile-add").onclick = async () => {
    const raw = window.prompt(tr("profile_new"), "");
    if (raw === null) return;
    const res = await api().create_profile(raw.trim());
    if (res.ok) {
      applyProfileSwitch(res);
      toast(tr("saved"), "ok");
    } else {
      toast(res.error, "err");
    }
  };
  $("btn-profile-del").onclick = async () => {
    if ((state.profiles || []).length <= 1) return;
    if (!window.confirm(tr("profile_confirm_del"))) return;
    const res = await api().delete_profile(state.activeProfileId);
    if (res.ok) applyProfileSwitch(res);
    else toast(res.error, "err");
  };

  document.querySelectorAll(".nav-item").forEach((b) => { b.onclick = () => switchView(b.dataset.view); });
  document.querySelectorAll("#import-tabs .seg").forEach((b) => { b.onclick = () => switchImportTab(b.dataset.itab); });

  // Topbar instant persistence (league / budget / currency)
  $("league-select").onchange = async () => {
    const league = $("league-select").value;
    if (!league) return;
    const res = await api().save_settings({ league });
    if (res?.ok && res.settings) state.settings = res.settings;
  };
  $("budget-input").onchange = async () => {
    const budget_amount = Number($("budget-input").value);
    if (!Number.isFinite(budget_amount) || budget_amount <= 0) return;
    const res = await api().save_settings({ budget_amount });
    if (res?.ok && res.settings) state.settings = res.settings;
  };
  $("currency-select").onchange = async () => {
    const budget_currency = $("currency-select").value;
    const res = await api().save_settings({ budget_currency });
    if (res?.ok && res.settings) state.settings = res.settings;
  };

  // Analyze button
  $("btn-analyze").onclick = async () => {
    $("btn-analyze").disabled = true;
    $("status-text").textContent = tr("ai_thinking");
    const res = await api().run_analysis(
      Number($("budget-input").value),
      $("currency-select").value,
      $("league-select").value,
    );
    if (!res.ok) {
      $("btn-analyze").disabled = false;
      $("status-text").textContent = "";
      toast(res.error, "err");
      return;
    }
    state.analysis = res.analysis;
    state.trade = res.trade || [];
    if (res.goals) state.goals = res.goals;
    if (res.ai_started) {
      state.aiThinking = true;
      state.aiRetryText = "";
      state.aiError = null;
    } else {
      $("btn-analyze").disabled = false;
      $("status-text").textContent = "";
    }
    renderAll();
  };

  wireSettingsView();
  wireGoalsView();
  wireImportView();
  wireAiView();
  wireTradeView();
  wireCompareView();
  wireTreeControls();
}

async function init() {
  wireShell();
  const s = await api().get_init_state();
  state.settings = s.settings;
  state.leagues = s.leagues || [];
  state.manual = s.manual;
  state.analysis = s.analysis;
  state.trade = s.trade || [];
  state.goals = s.goals || [];
  state.chat = s.chat || [];
  state.aiPassives = Array.isArray(s.ai_passives) ? s.ai_passives : [];
  state.aiRouteFocusId = null;
  state.profiles = s.profiles || [];
  state.activeProfileId = s.active_profile_id || "default";
  state.updateInfo = s.update_info || null;
  state.priceCheck = s.price_check || null;
  state.captureMode = s.capture_mode;
  state.detectedClientLog = s.detected_client_log || "";
  state.recentClientChars = s.recent_client_chars || [];
  state.oauthEmailTpl = s.oauth_email_template;
  $("pob-code").value = s.pob_code || (state.activeProfileId === "default" ? state.settings?.last_pob_code || "" : "");
  renderAll();
  document.documentElement.dataset.appReady = "1";
}

let _booted = false;
async function boot() {
  if (_booted) return;
  _booted = true;
  await init();
}

window.addEventListener("pywebviewready", boot);
if (window.pywebview && window.pywebview.api) {
  boot();
}
