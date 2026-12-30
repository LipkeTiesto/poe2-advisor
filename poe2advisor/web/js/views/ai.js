// AI Advice streaming chat view and controls.
import { state } from "../state.js";
import { tr } from "../i18n.js";
import { $, api, esc, toast } from "../api.js";
import { renderMd, stripStreamingJson, wireMdLinks } from "../markdown.js";
import { getAllocatedSet } from "../tree_canvas.js";
import { renderAiPassivePlan, renderTreeAiRouteCard } from "./passives.js";

export function renderChat() {
  const el = $("ai-stream");
  const sendBtn = $("btn-chat-send");
  const chatIn = $("chat-input");
  const clearBtn = $("btn-chat-clear");
  const stopBtn = $("btn-ai-stop");
  const ctxPill = $("ai-ctx-pill");
  if (ctxPill) {
    const nCount = getAllocatedSet().size;
    if (nCount > 0) {
      const cls = state.analysis?.ascendancy || state.analysis?.class_name || "";
      const baseTxt = tr("ai_ctx_passives").replace("{n}", String(nCount));
      ctxPill.textContent = cls ? `${baseTxt} · ${cls}` : baseTxt;
      ctxPill.hidden = false;
    } else {
      ctxPill.hidden = true;
    }
  }
  renderAiPassivePlan();
  if (sendBtn) sendBtn.disabled = !!state.aiThinking;
  if (chatIn) chatIn.disabled = !!state.aiThinking;
  if (clearBtn) clearBtn.disabled = !!state.aiThinking;
  if (stopBtn) stopBtn.hidden = !state.aiThinking;
  if (!state.chat.length && !state.aiThinking && !state.aiStreamingText && !state.aiError) {
    el.innerHTML = `<div class="msg"><p class="muted">${esc(tr("ai_empty"))}</p></div>`;
    return;
  }
  const errHtml = state.aiError ? `
    <div class="msg error-card">
      ${state.aiError.question ? `<div class="err-q">${esc(state.aiError.question)}</div>` : ""}
      <div class="err-text"><b>Error:</b> ${esc(state.aiError.error)}</div>
      <div class="btn-row">
        <button class="btn-primary small" id="btn-ai-retry">${esc(tr("ai_retry_btn"))}</button>
        ${state.aiError.question ? `<button class="btn-secondary small" id="btn-ai-edit">${esc(tr("ai_edit_btn"))}</button>` : ""}
      </div>
    </div>` : "";
  const thinkingText = state.aiRetryText || tr("ai_thinking");
  let streamHtml = "";
  if (state.aiThinking) {
    const cleanStream = state.aiStreamingText ? stripStreamingJson(state.aiStreamingText) : "";
    if (cleanStream) {
      streamHtml = `<div class="msg md streaming">${renderMd(cleanStream)}<span class="streaming-cursor"></span></div>`;
    } else {
      streamHtml = `<div class="msg muted">${esc(thinkingText)}</div>`;
    }
  }
  el.innerHTML = state.chat.map((m) =>
    m.role === "user"
      ? `<div class="msg user">${esc(m.content)}</div>`
      : `<div class="msg md">${renderMd(m.content)}</div>`
  ).join("") + streamHtml + errHtml;
  wireMdLinks(el);
  const rb = $("btn-ai-retry");
  if (rb) {
    rb.onclick = async () => {
      state.aiError = null;
      state.aiRetryText = "";
      state.aiStreamingText = "";
      state.aiThinking = true;
      renderChat();
      const res = await api().retry_last_ai();
      if (!res.ok) {
        state.aiThinking = false;
        toast(res.error, "err");
        renderChat();
      } else if (res.full_chat) {
        state.chat = res.full_chat;
        renderChat();
      }
    };
  }
  const eb = $("btn-ai-edit");
  if (eb && state.aiError?.question) {
    eb.onclick = () => {
      $("chat-input").value = state.aiError.question;
      $("chat-input").focus();
      state.aiError = null;
      renderChat();
    };
  }
  el.scrollTop = el.scrollHeight;
}

export function wireAiView() {
  $("btn-ai-stop").onclick = async () => {
    await api().cancel_ai("main");
  };
  $("btn-chat-clear").onclick = async () => {
    const res = await api().clear_chat();
    if (res.ok) {
      state.chat = [];
      state.aiPassives = [];
      state.aiRouteFocusId = null;
      state.aiError = null;
      state.aiStreamingText = "";
      renderChat();
      renderTreeAiRouteCard();
    } else {
      toast(res.error, "err");
    }
  };
  $("chat-form").onsubmit = async (e) => {
    e.preventDefault();
    if (state.aiThinking) return;
    const q = $("chat-input").value.trim();
    if (!q) return;
    $("chat-input").value = "";
    state.aiError = null;
    state.aiRetryText = "";
    state.aiStreamingText = "";
    state.aiThinking = true;
    renderChat();
    const res = await api().send_chat(q);
    if (!res.ok) {
      state.aiThinking = false;
      $("chat-input").value = q;
      toast(res.error, "err");
      renderChat();
      return;
    }
    state.chat = res.full_chat || [];
    renderChat();
  };
}
