// Safe lightweight Markdown -> HTML renderer and streaming JSON stripper.
import { api, esc } from "./api.js";

export function renderMd(md) {
  if (!md) return "";
  const lines = String(md).replace(/\r\n/g, "\n").split("\n");
  let out = "";
  let list = null;
  let inFence = false;
  let fenceBuf = [];
  const inline = (s) => {
    const codes = [];
    let t = esc(s).replace(/`([^`]+)`/g, (_, c) => {
      codes.push(`<code>${c}</code>`);
      return `\u0000C${codes.length - 1}\u0000`;
    });
    t = t.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, lbl, url) =>
      `<a href="#" data-ext-url="${url}">${lbl}</a>`
    );
    t = t.replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
    t = t.replace(/\*([^*]+)\*/g, "<i>$1</i>");
    return t.replace(/\u0000C(\d+)\u0000/g, (_, idx) => codes[Number(idx)]);
  };
  const isTableSep = (s) => /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$/.test(s);
  const splitRow = (s) => s.trim().replace(/^\|/, "").replace(/\|$/, "").split("|").map((c) => c.trim());
  const closeList = () => { if (list) { out += `</${list}>`; list = null; } };

  for (let i = 0; i < lines.length; i++) {
    const raw = lines[i];
    const line = raw.trimEnd();
    if (line.trim().startsWith("```")) {
      if (inFence) {
        out += `<pre><code>${esc(fenceBuf.join("\n"))}</code></pre>`;
        fenceBuf = [];
        inFence = false;
      } else {
        closeList();
        inFence = true;
      }
      continue;
    }
    if (inFence) {
      fenceBuf.push(raw);
      continue;
    }
    if (!line.trim()) { closeList(); continue; }
    if (line.includes("|") && i + 1 < lines.length && isTableSep(lines[i + 1])) {
      closeList();
      const headers = splitRow(line);
      out += `<table class="md-table"><thead><tr>${headers.map((h) => `<th>${inline(h)}</th>`).join("")}</tr></thead><tbody>`;
      i += 2;
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
        const cells = splitRow(lines[i]);
        out += `<tr>${cells.map((c) => `<td>${inline(c)}</td>`).join("")}</tr>`;
        i++;
      }
      out += "</tbody></table>";
      i--;
      continue;
    }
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
  if (inFence) {
    out += `<pre><code>${esc(fenceBuf.join("\n"))}</code></pre>`;
  }
  closeList();
  return out;
}

export function wireMdLinks(container) {
  if (!container) return;
  container.querySelectorAll("a[data-ext-url]").forEach((a) => {
    a.onclick = (e) => {
      e.preventDefault();
      api().open_url(a.dataset.extUrl);
    };
  });
}

export function stripStreamingJson(md) {
  let s = String(md || "");
  s = s.replace(/```json[\s\S]*?```/gi, "");
  const openIdx = s.search(/```json\b/i);
  if (openIdx !== -1) s = s.slice(0, openIdx);
  return s.trim();
}
