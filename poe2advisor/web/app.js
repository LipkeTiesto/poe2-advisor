(() => {
  const GEAR_SLOTS = ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"];

  const I18N = {
    uk: {
      app_title: "PoE2 Порадник",
      no_char: "Персонаж не доданий",
      no_char_hint: "Перейди у «Персонаж»",
      nav_overview: "Огляд",
      nav_import: "Персонаж",
      nav_ai: "Поради AI",
      nav_trade: "Трейд",
      nav_compare: "Порівняння",
      settings: "Налаштування",
      league: "Ліга",
      budget: "Бюджет",
      analyze: "Проаналізувати",
      itab_manual: "З гри (Ctrl+C + Скриншот)",
      itab_oauth: "Path of Exile (OAuth)",
      itab_pob: "PoB2 код",
      capture_title: "Автозбір шмоту через Ctrl+C",
      capture_desc: "Увімкни режим, перейди в гру, наведи по черзі на свої речі й натисни Ctrl+C. Апка сама розкладе кожну річ у потрібний слот (працює і для гемів).",
      paste_item_btn: "Вставити предмет з буфера",
      clear_char: "Очистити",
      shot_title: "Скриншот статів (C) або скілів (G)",
      shot_desc: "Зроби Win+Shift+S, потім натисни Ctrl+V прямо тут або кнопку нижче. AI прочитає Life, ES, DPS, резисти та скіли.",
      shot_clip_btn: "Вставити скриншот з буфера",
      shot_file_btn: "Обрати файл…",
      manual_stats_title: "Основні стати",
      save: "Зберегти",
      cancel: "Скасувати",
      lbl_name: "Ім'я",
      lbl_class: "Клас",
      lbl_level: "Рівень",
      skills: "Скіли",
      oauth_title: "Прямий вхід через Path of Exile (OAuth 2.1)",
      oauth_desc: "Офіційна авторизація GGG: в один клік тягне персонажів, шмот, геми і пасивки без PoB2.",
      oauth_email: "Контактний email",
      oauth_login: "Увійти через Path of Exile",
      oauth_refresh: "Оновити список",
      oauth_logout: "Вийти",
      oauth_import: "Завантажити персонажа",
      oauth_connected: "Підключено",
      oauth_disconnected: "Не підключено",
      oauth_template_title: "Немає Client ID? Надішли запит у GGG",
      oauth_template_hint: "Надішли цей текст на oauth@grindinggear.com. Коли отримаєш client_id, встав його вище.",
      copy_email: "Скопіювати лист",
      pob_title: "Імпорт із Path of Building 2",
      pob_desc: "Запасний варіант із найточнішими цифрами DPS/EHP та повним деревом пасивок. Встав код PoB2 або посилання pobb.in.",
      pob_ph: "Встав код PoB2 або посилання pobb.in…",
      paste: "Вставити",
      pob_import: "Імпортувати PoB2",
      chat_ph: "Постав питання про свій білд…",
      send: "Надіслати",
      trade_hint: "Рекомендовані пошуки на офіційному трейд-сайті для найслабших слотів під твій рівень і бюджет.",
      trade_open: "Відкрити ↗",
      trade_empty: "Натисни «Проаналізувати», щоб згенерувати трейд-пошуки.",
      compare_clip: "Порівняти з буфера",
      ask_ai: "Спитати AI",
      compare_empty: "Наведи на предмет у грі й натисни Ctrl+C — порівняння з'явиться тут і в міні-вікні поверх гри.",
      compare_stat: "Стат",
      compare_new: "Новий",
      compare_cur: "Вдягнуто",
      compare_diff: "Різниця",
      s_language: "Мова інтерфейсу",
      s_provider: "AI-провайдер",
      s_key: "API-ключ",
      s_key_help: "Ключ Gemini: aistudio.google.com/apikey (безкоштовний ліміт). Зберігається лише локально.",
      s_model: "Модель",
      s_models_refresh: "Список",
      s_test: "Перевірити",
      s_ollama: "Адреса Ollama",
      s_clipboard: "Порівнювати предмети по Ctrl+C у грі",
      s_popup: "Показувати міні-вікно поверх гри (без втрати фокусу)",
      welcome_title: "Додай персонажа, щоб почати",
      welcome_sub: "Обери найзручніший спосіб імпорту:",
      w_manual_t: "1. Прямо з гри (без PoB2)",
      w_manual_d: "Збери шмот через Ctrl+C + скриншот вікна персонажа (C) для AI.",
      w_oauth_t: "2. Path of Exile OAuth",
      w_oauth_d: "Повністю автоматично в 1 клік (потрібен client_id від GGG).",
      w_pob_t: "3. Код PoB2 (запасний)",
      w_pob_d: "Точні DPS/EHP і дерево пасивок із Path of Building 2.",
      issues_title: "Проблеми (автоперевірка)",
      no_issues: "Критичних проблем не знайдено",
      gear_title: "Спорядження",
      weakest: "найслабший",
      res_title: "Резисти (кап 75%)",
      tree_title: "Пасивне дерево",
      nearby: "Поруч не взяті",
      ai_empty: "Натисни «Проаналізувати» вгорі, щоб отримати розбір білда, або постав питання в чаті нижче.",
      ai_thinking: "AI аналізує…",
      copied: "Скопійовано в буфер",
      saved: "Збережено",
      empty_slot: "Порожньо",
      blocked: "заблоковано",
      blocked_by_label: "Заблоковано",
    },
    en: {
      app_title: "PoE2 Advisor",
      no_char: "No character loaded",
      no_char_hint: "Go to Import",
      nav_overview: "Overview",
      nav_import: "Import",
      nav_ai: "AI Advice",
      nav_trade: "Trade",
      nav_compare: "Compare",
      settings: "Settings",
      league: "League",
      budget: "Budget",
      analyze: "Analyze",
      itab_manual: "In-game (Ctrl+C + Screenshot)",
      itab_oauth: "Path of Exile (OAuth)",
      itab_pob: "PoB2 Code",
      capture_title: "Auto-collect gear via Ctrl+C",
      capture_desc: "Enable this mode, switch to PoE2, hover each item and press Ctrl+C. It fills your slots automatically (works for gems too).",
      paste_item_btn: "Paste item from clipboard",
      clear_char: "Clear",
      shot_title: "Stats (C) or Skills (G) screenshot",
      shot_desc: "Take a Win+Shift+S snip, press Ctrl+V here or click below. AI reads Life, ES, DPS, resists, and skills.",
      shot_clip_btn: "Paste screenshot from clipboard",
      shot_file_btn: "Choose file…",
      manual_stats_title: "Core stats",
      save: "Save",
      cancel: "Cancel",
      lbl_name: "Name",
      lbl_class: "Class",
      lbl_level: "Level",
      skills: "Skills",
      oauth_title: "Direct sign-in via Path of Exile (OAuth 2.1)",
      oauth_desc: "Official GGG auth: one-click import of characters, gear, gems, and passives without PoB2.",
      oauth_email: "Contact email",
      oauth_login: "Sign in with Path of Exile",
      oauth_refresh: "Refresh list",
      oauth_logout: "Sign out",
      oauth_import: "Import character",
      oauth_connected: "Connected",
      oauth_disconnected: "Not connected",
      oauth_template_title: "No Client ID yet? Request one from GGG",
      oauth_template_hint: "Email this template to oauth@grindinggear.com. Paste your client_id above once approved.",
      copy_email: "Copy email",
      pob_title: "Import from Path of Building 2",
      pob_desc: "Fallback with exact DPS/EHP and full passive tree. Paste a PoB2 code or pobb.in link.",
      pob_ph: "Paste PoB2 code or pobb.in link…",
      paste: "Paste",
      pob_import: "Import PoB2",
      chat_ph: "Ask a question about your build…",
      send: "Send",
      trade_hint: "Suggested searches on the official trade site for your weakest slots within your level & budget.",
      trade_open: "Open ↗",
      trade_empty: "Click “Analyze” to generate trade searches.",
      compare_clip: "Compare from clipboard",
      ask_ai: "Ask AI",
      compare_empty: "Hover any item in game and press Ctrl+C to compare it against your equipped slot.",
      compare_stat: "Stat",
      compare_new: "New",
      compare_cur: "Equipped",
      compare_diff: "Diff",
      s_language: "Interface language",
      s_provider: "AI provider",
      s_key: "API key",
      s_key_help: "Gemini key: aistudio.google.com/apikey (free tier). Stored locally only.",
      s_model: "Model",
      s_models_refresh: "List",
      s_test: "Test",
      s_ollama: "Ollama URL",
      s_clipboard: "Compare items on Ctrl+C in game",
      s_popup: "Show mini toast over the game (no focus steal)",
      welcome_title: "Add a character to get started",
      welcome_sub: "Pick the easiest import method:",
      w_manual_t: "1. Straight from game (no PoB2)",
      w_manual_d: "Collect gear with Ctrl+C + screenshot (C) for AI.",
      w_oauth_t: "2. Path of Exile OAuth",
      w_oauth_d: "One-click automatic import (needs GGG client_id).",
      w_pob_t: "3. PoB2 code (fallback)",
      w_pob_d: "Exact DPS/EHP and passive tree from Path of Building 2.",
      issues_title: "Issues (auto-check)",
      no_issues: "No critical issues found",
      gear_title: "Equipment",
      weakest: "weakest",
      res_title: "Resistances (75% cap)",
      tree_title: "Passive tree",
      nearby: "Nearby unallocated",
      ai_empty: "Click “Analyze” above to review your build, or ask a question in the chat below.",
      ai_thinking: "AI is analyzing…",
      copied: "Copied to clipboard",
      saved: "Saved",
      empty_slot: "Empty",
      blocked: "blocked",
      blocked_by_label: "Blocked by",
    }
  };

  let state = {
    settings: null,
    leagues: [],
    manual: null,
    analysis: null,
    trade: [],
    chat: [],
    aiThinking: false,
    compare: null,
    compareAi: "",
    selectedSlot: null,
    captureMode: false,
    oauthEmailTpl: "",
  };
  let draftKeys = {};
  let draftModels = {};
  let curModalProvider = "gemini";

  const $ = (id) => document.getElementById(id);
  const tr = (k) => (I18N[state.settings?.language || "uk"] || I18N.uk)[k] || k;
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const api = () => window.pywebview.api;

  function toast(msg, kind = "ok") {
    const el = $("app-toast");
    el.textContent = msg;
    el.className = `app-toast ${kind}`;
    el.hidden = false;
    clearTimeout(toast._t);
    toast._t = setTimeout(() => { el.hidden = true; }, 3200);
  }

  function applyI18n() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = tr(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      el.placeholder = tr(el.dataset.i18nPh);
    });
    document.documentElement.lang = state.settings?.language || "uk";
  }

  // Safe lightweight Markdown -> HTML renderer
  function renderMd(md) {
    if (!md) return "";
    const lines = String(md).replace(/\r\n/g, "\n").split("\n");
    let out = "";
    let list = null;
    const inline = (s) => esc(s)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>")
      .replace(/\*([^*]+)\*/g, "<i>$1</i>");
    const closeList = () => { if (list) { out += `</${list}>`; list = null; } };
    for (const raw of lines) {
      const line = raw.trimEnd();
      if (!line.trim()) { closeList(); continue; }
      let m;
      if ((m = line.match(/^#{1,3}\s+(.*)$/))) {
        closeList();
        out += `<h3>${inline(m[1])}</h3>`;
      } else if ((m = line.match(/^[-*]\s+(.*)$/))) {
        if (list !== "ul") { closeList(); out += "<ul>"; list = "ul"; }
        out += `<li>${inline(m[1])}</li>`;
      } else if ((m = line.match(/^\d+\.\s+(.*)$/))) {
        if (list !== "ol") { closeList(); out += "<ol>"; list = "ol"; }
        out += `<li>${inline(m[1])}</li>`;
      } else {
        closeList();
        out += `<p>${inline(line)}</p>`;
      }
    }
    closeList();
    return out;
  }

  function switchView(name) {
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === name));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${name}`));
  }

  function switchImportTab(name) {
    document.querySelectorAll("#import-tabs .seg").forEach((b) => b.classList.toggle("active", b.dataset.itab === name));
    document.querySelectorAll(".itab").forEach((t) => t.classList.toggle("active", t.id === `itab-${name}`));
  }

  function fmtNum(v) {
    if (v === undefined || v === null || Number.isNaN(v)) return "—";
    return Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  }

  function renderBadge() {
    const a = state.analysis;
    const badge = $("char-badge");
    if (!a) {
      badge.classList.add("empty");
      $("badge-title").textContent = tr("no_char");
      $("badge-meta").textContent = tr("no_char_hint");
      return;
    }
    badge.classList.remove("empty");
    const srcLabel = { manual: "Ctrl+C", oauth: "OAuth", pob: "PoB2" }[a.source] || a.source;
    $("badge-title").textContent = a.ascendancy || a.class_name || "Exile";
    $("badge-meta").textContent = `Lv ${a.level} · ${srcLabel}`;
  }

  function renderOverview() {
    const el = $("view-overview");
    const a = state.analysis;
    if (!a) {
      el.innerHTML = `
        <div class="empty-state">
          <h2>${esc(tr("welcome_title"))}</h2>
          <p class="muted">${esc(tr("welcome_sub"))}</p>
          <div class="step-cards">
            <div class="step-card" data-jump="manual"><b>${esc(tr("w_manual_t"))}</b><span>${esc(tr("w_manual_d"))}</span></div>
            <div class="step-card" data-jump="oauth"><b>${esc(tr("w_oauth_t"))}</b><span>${esc(tr("w_oauth_d"))}</span></div>
            <div class="step-card" data-jump="pob"><b>${esc(tr("w_pob_t"))}</b><span>${esc(tr("w_pob_d"))}</span></div>
          </div>
        </div>`;
      el.querySelectorAll(".step-card").forEach((c) => {
        c.onclick = () => { switchView("import"); switchImportTab(c.dataset.jump); };
      });
      return;
    }
    const st = a.stats || {};
    const dps = st.CombinedDPS ?? st.TotalDPS ?? st.FullDPS;
    const kpis = [
      ["Life", fmtNum(st.Life)],
      ["Energy Shield", fmtNum(st.EnergyShield)],
      ["Mana", fmtNum(st.Mana)],
      ["Spirit", fmtNum(st.Spirit)],
      ["DPS", fmtNum(dps)],
      ["EHP", fmtNum(st.TotalEHP)],
    ];
    const resMeta = [
      ["fire_res", "Fire", "#f97316"],
      ["cold_res", "Cold", "#38bdf8"],
      ["lightning_res", "Lightning", "#facc15"],
      ["chaos_res", "Chaos", "#a78bfa"],
    ];
    if (!state.selectedSlot && a.slots.length) state.selectedSlot = a.slots[0].slot;
    const selObj = a.slots.find((s) => s.slot === state.selectedSlot) || a.slots[0];

    el.innerHTML = `
      <div class="kpi-grid">
        ${kpis.map(([l, v]) => `<div class="kpi"><div class="kpi-label">${esc(l)}</div><div class="kpi-value">${esc(v)}</div></div>`).join("")}
      </div>

      <div class="card">
        <h3>${esc(tr("res_title"))}</h3>
        <div class="res-grid">
          ${resMeta.map(([k, l, col]) => {
            const val = a.res[k] ?? 0;
            const pct = Math.max(0, Math.min(100, (val / 75) * 100));
            const ok = k === "chaos_res" ? val >= 0 : val >= 75;
            const grad = ok
              ? `linear-gradient(90deg, ${col}bb 0%, ${col} 100%)`
              : "linear-gradient(90deg, #ef4444bb 0%, #f87171 100%)";
            return `<div class="res-item">
              <div class="res-top"><span>${l}</span><b style="color:${ok ? col : "var(--bad)"}">${val}%</b></div>
              <div class="res-bar"><div class="res-fill" style="width:${pct}%;background:${grad}"></div></div>
            </div>`;
          }).join("")}
        </div>
      </div>

      <div class="card">
        <h3>${esc(tr("issues_title"))}</h3>
        ${a.issues.length
          ? `<ul class="issue-list">${a.issues.map((i) => `<li class="issue-item"><span class="dot sev${i.severity}"></span><span>${esc(i.text)}</span></li>`).join("")}</ul>`
          : `<p class="muted">${esc(tr("no_issues"))}</p>`}
      </div>

      <div class="gear-layout">
        <div class="card">
          <h3>${esc(tr("gear_title"))}</h3>
          <div class="gear-grid">
            ${a.slots.map((s) => {
              const cls = ["gear-slot"];
              if (s.slot === state.selectedSlot) cls.push("selected");
              if (s.weakest) cls.push("weakest");
              if (s.blocked_by) cls.push("blocked");
              const rcls = s.item ? `rarity-${s.item.rarity}` : (s.blocked_by ? "muted" : "");
              const topRight = s.blocked_by
                ? `<span>🔒 ${esc(tr("blocked"))}</span>`
                : (s.weakest ? `<span class="weak-tag">${esc(tr("weakest"))}</span>` : (s.score !== null ? `<span>${s.score}</span>` : ""));
              const bodyName = s.blocked_by
                ? esc(s.blocked_by)
                : (s.item ? esc(s.item.title) : esc(tr("empty_slot")));
              return `<button class="${cls.join(" ")}" data-slot="${esc(s.slot)}">
                <div class="gear-slot-top">
                  <span>${esc(s.slot)}</span>
                  ${topRight}
                </div>
                <div class="gear-slot-name ${rcls}">${bodyName}</div>
              </button>`;
            }).join("")}
          </div>
        </div>
        <div class="card item-detail">
          ${selObj && selObj.blocked_by ? `
            <h3>${esc(selObj.slot)}</h3>
            <p class="muted">🔒 ${esc(tr("blocked_by_label"))}: ${esc(selObj.blocked_by)}</p>
          ` : (selObj && selObj.item ? `
            <h3 class="rarity-${esc(selObj.item.rarity)}">${esc(selObj.item.title)}</h3>
            <div class="muted small">${esc(selObj.slot)} · ${esc(selObj.item.rarity)}${selObj.item.item_level ? ` · ilvl ${selObj.item.item_level}` : ""}</div>
            <pre>${esc(selObj.item.text)}</pre>
          ` : `<h3>${esc(selObj?.slot || "")}</h3><p class="muted">${esc(tr("empty_slot"))}</p>`)}
        </div>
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

      ${a.tree ? `
      <div class="card">
        <h3>${esc(tr("tree_title"))} (${a.tree.allocated})</h3>
        <p class="muted small">Keystones: ${esc(a.tree.keystones.map((n) => n.name).join(", ") || "—")} · Notables: ${esc(a.tree.notables.map((n) => n.name).join(", ") || "—")}</p>
        ${a.tree.nearby.length ? `<p class="muted small" style="margin-top:6px"><b>${esc(tr("nearby"))}:</b> ${esc(a.tree.nearby.slice(0, 14).map((n) => `${n.name} (${n.dist})`).join(", "))}</p>` : ""}
      </div>` : ""}
    `;
    el.querySelectorAll(".gear-slot").forEach((b) => {
      b.onclick = () => { state.selectedSlot = b.dataset.slot; renderOverview(); };
    });
  }

  function renderManual() {
    const m = state.manual || { items: {}, stats: {}, skills: [], gear_count: 0, gear_total: 10 };
    $("toggle-capture").checked = !!state.captureMode;
    $("nav-capture-pill").hidden = !state.captureMode;
    $("gear-count").textContent = `${m.gear_count || 0} / ${m.gear_total || 10}`;

    const blockedMap = state.analysis?.blocked_slots || {};
    $("manual-slots").innerHTML = GEAR_SLOTS.map((slot) => {
      const it = (m.items || {})[slot];
      const bReason = !it && blockedMap[slot];
      if (bReason) {
        return `<div class="slot-chip blocked" title="${esc(bReason)}">
          <span class="slot-chip-name muted"><b>${esc(slot)}:</b> 🔒 ${esc(tr("blocked"))}</span>
        </div>`;
      }
      return `<div class="slot-chip ${it ? "filled" : ""}">
        <span class="slot-chip-name ${it ? `rarity-${it.rarity}` : "muted"}"><b>${esc(slot)}:</b> ${it ? esc(it.title) : "—"}</span>
        ${it ? `<button data-rm-slot="${esc(slot)}" title="Remove">×</button>` : ""}
      </div>`;
    }).join("");
    $("manual-slots").querySelectorAll("button[data-rm-slot]").forEach((b) => {
      b.onclick = async () => {
        const res = await api().remove_manual_item(b.dataset.rmSlot);
        if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
      };
    });

    $("m-name").value = m.name || "";
    $("m-class").value = m.class_name || "";
    $("m-level").value = m.level || 1;
    ["Life", "EnergyShield", "CombinedDPS", "FireResist", "ColdResist", "LightningResist", "ChaosResist", "Spirit", "Armour"].forEach((k) => {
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
        if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
      };
    });
  }

  function renderOAuth() {
    const s = state.settings;
    if (!s) return;
    $("oauth-client-id").value = s.oauth_client_id || "";
    $("oauth-email").value = s.oauth_contact_email || "";
    const pill = $("oauth-state-pill");
    pill.textContent = s.oauth_signed_in ? tr("oauth_connected") : tr("oauth_disconnected");
    pill.className = `status-pill ${s.oauth_signed_in ? "ok" : ""}`;
    $("oauth-email-tpl").textContent = state.oauthEmailTpl || "";
  }

  function renderChat() {
    const el = $("ai-stream");
    if (!state.chat.length && !state.aiThinking) {
      el.innerHTML = `<div class="msg"><p class="muted">${esc(tr("ai_empty"))}</p></div>`;
      return;
    }
    el.innerHTML = state.chat.map((m) =>
      m.role === "user"
        ? `<div class="msg user">${esc(m.content)}</div>`
        : `<div class="msg md">${renderMd(m.content)}</div>`
    ).join("") + (state.aiThinking ? `<div class="msg muted">${esc(tr("ai_thinking"))}</div>` : "");
    el.scrollTop = el.scrollHeight;
  }

  function renderTrade() {
    const el = $("trade-list");
    if (!state.trade.length) {
      el.innerHTML = `<div class="card"><p class="muted">${esc(tr("trade_empty"))}</p></div>`;
      return;
    }
    el.innerHTML = state.trade.map((r) => `
      <div class="trade-row">
        <div class="trade-slot">${esc(r.slot)}</div>
        <div class="trade-what">${esc(r.what)}</div>
        <div class="muted" style="text-align:center">${r.total ?? "…"}</div>
        <div class="trade-price">${esc(r.price)}</div>
        <div class="trade-src">${esc(r.source)}</div>
        <button class="btn-secondary small" ${r.url ? `data-url="${esc(r.url)}"` : "disabled"}>${esc(tr("trade_open"))}</button>
      </div>`).join("");
    el.querySelectorAll("button[data-url]").forEach((b) => {
      b.onclick = () => api().open_url(b.dataset.url);
    });
  }

  function renderCompare() {
    const el = $("compare-body");
    const c = state.compare;
    $("btn-cmp-ai").disabled = !c || c.verdict === "noslot";
    if (!c) {
      el.innerHTML = `<div class="card"><p class="muted">${esc(tr("compare_empty"))}</p></div>`;
      return;
    }
    el.innerHTML = `
      <div class="verdict-banner">
        <div class="muted small">${esc(c.new?.title || "")}${c.slot ? ` → ${esc(c.slot)}` : ""}</div>
        <div class="verdict-title" style="color:${esc(c.verdict_color)}">${esc(c.verdict_text)}</div>
      </div>
      ${c.diff?.length ? `
      <div class="card">
        <table class="cmp-table">
          <thead><tr><th>${esc(tr("compare_stat"))}</th><th>${esc(tr("compare_new"))}</th><th>${esc(tr("compare_cur"))}</th><th>${esc(tr("compare_diff"))}</th></tr></thead>
          <tbody>
            ${c.diff.map((d) => {
              const cls = d.delta > 0 ? "pos" : d.delta < 0 ? "neg" : "muted";
              return `<tr><td>${esc(d.label)}</td><td>${d.new}</td><td>${d.cur}</td><td class="${cls}">${d.delta > 0 ? "+" : ""}${d.delta}</td></tr>`;
            }).join("")}
          </tbody>
        </table>
      </div>` : ""}
      ${state.compareAi ? `<div class="card md"><h3>AI</h3>${renderMd(state.compareAi)}</div>` : ""}
      <div class="grid-2">
        <div class="card item-detail">
          <h3 class="rarity-${esc(c.new?.rarity || "Normal")}">${esc(tr("compare_new"))}</h3>
          <pre>${esc(c.new?.text || "")}</pre>
        </div>
        <div class="card item-detail">
          <h3 class="rarity-${esc(c.current?.rarity || "Normal")}">${esc(tr("compare_cur"))}</h3>
          <pre>${esc(c.current?.text || tr("empty_slot"))}</pre>
        </div>
      </div>
    `;
  }

  function renderLeagues() {
    const sel = $("league-select");
    const cur = state.settings?.league || sel.value;
    sel.innerHTML = (state.leagues.length ? state.leagues : ["Standard"])
      .map((l) => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
    if (cur && state.leagues.includes(cur)) sel.value = cur;
  }

  function renderAll() {
    applyI18n();
    renderBadge();
    renderOverview();
    renderManual();
    renderOAuth();
    renderChat();
    renderTrade();
    renderCompare();
    renderLeagues();
    if (state.settings) {
      $("budget-input").value = state.settings.budget_amount ?? 10;
      $("currency-select").value = state.settings.budget_currency || "exalted";
      if (state.settings.last_pob_code && !$("pob-code").value) {
        $("pob-code").value = state.settings.last_pob_code;
      }
    }
  }

  // Events pushed from Python backend
  window.onAppEvent = (ev) => {
    const { type, data } = ev || {};
    if (type === "leagues") {
      state.leagues = data.leagues || [];
      if (state.settings) state.settings.league = data.selected;
      renderLeagues();
    } else if (type === "manual_captured") {
      state.manual = data.manual;
      state.analysis = data.analysis;
      renderBadge();
      renderManual();
      renderOverview();
      toast(`✓ ${data.slot}: ${data.title}`, "ok");
    } else if (type === "clipboard_compare") {
      state.compare = data;
      state.compareAi = "";
      renderCompare();
    } else if (type === "trade_update") {
      state.trade = data || [];
      renderTrade();
    } else if (type === "ai_done") {
      state.aiThinking = false;
      state.chat = data.full_chat || [{ role: "assistant", content: data.markdown }];
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      renderChat();
      switchView("ai");
    } else if (type === "chat_done") {
      state.aiThinking = false;
      state.chat = data.full_chat || [];
      renderChat();
    } else if (type === "ai_error") {
      state.aiThinking = false;
      $("status-text").textContent = "";
      $("btn-analyze").disabled = false;
      state.chat.push({ role: "assistant", content: `**Error:** ${data.error}` });
      renderChat();
      toast(data.error, "err");
    } else if (type === "compare_ai_done") {
      state.compareAi = data.markdown;
      $("btn-cmp-ai").disabled = false;
      renderCompare();
    } else if (type === "compare_ai_error") {
      $("btn-cmp-ai").disabled = false;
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
    }
  };

  function fillOAuthChars(chars) {
    const wrap = $("oauth-chars-wrap");
    const sel = $("oauth-chars");
    if (!chars.length) { wrap.hidden = true; return; }
    wrap.hidden = false;
    sel.innerHTML = chars.map((c) => `<option value="${esc(c.name)}">${esc(c.name)} — Lv ${c.level} ${esc(c.class)} (${esc(c.league)})</option>`).join("");
  }

  // Settings modal helpers
  function openSettings() {
    const s = state.settings;
    draftKeys = { ...(s.api_keys || {}) };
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
    $("s-test-out").textContent = "";
    $("settings-modal").hidden = false;
  }
  function loadProviderFields() {
    $("s-key").value = draftKeys[curModalProvider] || "";
    $("s-key").disabled = curModalProvider === "ollama";
    $("s-model").value = draftModels[curModalProvider] || state.settings.default_models[curModalProvider] || "";
  }
  function storeProviderFields() {
    draftKeys[curModalProvider] = $("s-key").value.trim();
    draftModels[curModalProvider] = $("s-model").value.trim();
  }

  async function handleScreenshotDataUrl(dataUrl) {
    $("shot-status").textContent = tr("ai_thinking");
    const res = await api().import_screenshot_data_url(dataUrl);
    if (res.ok) {
      state.manual = res.manual;
      state.analysis = res.analysis;
      renderAll();
      $("shot-status").textContent = `✓ Updated: ${(res.updated || []).join(", ")}`;
      toast(tr("saved"), "ok");
    } else {
      $("shot-status").textContent = res.error;
      toast(res.error, "err");
    }
  }

  function wire() {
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

    document.querySelectorAll(".nav-item").forEach((b) => { b.onclick = () => switchView(b.dataset.view); });
    document.querySelectorAll("#import-tabs .seg").forEach((b) => { b.onclick = () => switchImportTab(b.dataset.itab); });

    $("btn-open-settings").onclick = openSettings;
    $("btn-close-settings").onclick = () => { $("settings-modal").hidden = true; };
    $("btn-cancel-settings").onclick = () => { $("settings-modal").hidden = true; };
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
            res.models.find((m) => m.includes("flash")) ||
            res.models[0];
          $("s-model").value = pick;
          draftModels[curModalProvider] = pick;
        }
        toast(`${res.models.length} models loaded`, "ok");
      } else {
        toast(res.error, "err");
      }
    };
    $("btn-test-llm").onclick = async () => {
      storeProviderFields();
      $("s-test-out").textContent = "Testing…";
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
      });
      if (res.ok) {
        state.settings = res.settings;
        state.analysis = res.analysis;
        state.oauthEmailTpl = res.oauth_email_template;
        $("settings-modal").hidden = true;
        renderAll();
        toast(tr("saved"), "ok");
      }
    };

    // Analyze button
    $("btn-analyze").onclick = async () => {
      $("btn-analyze").disabled = true;
      $("status-text").textContent = tr("ai_thinking");
      const res = await api().run_analysis(
        Number($("budget-input").value),
        $("currency-select").value,
        $("league-select").value
      );
      if (!res.ok) {
        $("btn-analyze").disabled = false;
        $("status-text").textContent = "";
        toast(res.error, "err");
        return;
      }
      state.analysis = res.analysis;
      state.trade = res.trade || [];
      if (res.ai_started) {
        state.aiThinking = true;
      } else {
        $("btn-analyze").disabled = false;
        $("status-text").textContent = "";
      }
      renderAll();
    };

    // Manual capture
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
        renderAll();
        toast(`✓ ${res.slot}: ${res.title}`, "ok");
      } else toast(res.error, "err");
    };
    $("btn-clear-manual").onclick = async () => {
      const res = await api().clear_manual();
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); }
    };
    $("btn-save-meta").onclick = async () => {
      const stats = {};
      ["Life", "EnergyShield", "CombinedDPS", "FireResist", "ColdResist", "LightningResist", "ChaosResist", "Spirit", "Armour"].forEach((k) => {
        stats[k] = $(`m-${k}`).value;
      });
      const res = await api().update_manual_meta({
        name: $("m-name").value,
        class_name: $("m-class").value,
        level: Number($("m-level").value) || 1,
        stats,
      });
      if (res.ok) { state.manual = res.manual; state.analysis = res.analysis; renderAll(); toast(tr("saved"), "ok"); }
    };

    // Screenshot paste / clipboard / file
    $("btn-shot-clip").onclick = async () => {
      $("shot-status").textContent = tr("ai_thinking");
      const res = await api().import_screenshot_clipboard();
      if (res.ok) {
        state.manual = res.manual;
        state.analysis = res.analysis;
        renderAll();
        $("shot-status").textContent = `✓ Updated: ${(res.updated || []).join(", ")}`;
        toast(tr("saved"), "ok");
      } else {
        $("shot-status").textContent = res.error;
        toast(res.error, "err");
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

    // OAuth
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
      $("oauth-status").textContent = "Waiting for browser authorization…";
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
      if (res.ok) { state.analysis = res.analysis; renderAll(); switchView("overview"); toast(name, "ok"); }
      else toast(res.error, "err");
    };
    $("btn-copy-email").onclick = async () => {
      await api().copy_text($("oauth-email-tpl").textContent);
      toast(tr("copied"), "ok");
    };

    // PoB2 fallback
    $("btn-pob-paste").onclick = async () => {
      try { $("pob-code").value = await navigator.clipboard.readText(); } catch (_) {}
    };
    $("btn-pob-import").onclick = async () => {
      const res = await api().import_pob($("pob-code").value);
      if (res.ok) { state.analysis = res.analysis; renderAll(); switchView("overview"); toast("PoB2 OK", "ok"); }
      else toast(res.error, "err");
    };

    // Chat
    $("chat-form").onsubmit = async (e) => {
      e.preventDefault();
      const q = $("chat-input").value.trim();
      if (!q) return;
      $("chat-input").value = "";
      state.aiThinking = true;
      const res = await api().send_chat(q);
      if (!res.ok) { state.aiThinking = false; toast(res.error, "err"); return; }
      state.chat = res.full_chat || [];
      renderChat();
    };

    // Compare
    $("btn-cmp-clip").onclick = async () => {
      const res = await api().compare_clipboard();
      if (res.ok) { state.compare = res.comparison; state.compareAi = ""; renderCompare(); }
      else toast(res.error, "err");
    };
    $("btn-cmp-ai").onclick = async () => {
      $("btn-cmp-ai").disabled = true;
      const res = await api().ask_ai_compare();
      if (!res.ok) { $("btn-cmp-ai").disabled = false; toast(res.error, "err"); }
    };
  }

  async function init() {
    wire();
    const s = await api().get_init_state();
    state.settings = s.settings;
    state.leagues = s.leagues || [];
    state.manual = s.manual;
    state.analysis = s.analysis;
    state.trade = s.trade || [];
    state.captureMode = s.capture_mode;
    state.oauthEmailTpl = s.oauth_email_template;
    renderAll();
  }

  window.addEventListener("pywebviewready", init);
})();
