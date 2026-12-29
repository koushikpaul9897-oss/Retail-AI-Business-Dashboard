(function () {
  const SUGGESTED_PROMPTS = [
    "Analyse my overall business performance.",
    "Generate a detailed business report.",
    "Which products are underperforming?",
    "Identify my biggest revenue opportunities.",
    "Analyse monthly sales trends.",
    "Where is my business losing profitability?",
  ];

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function renderMarkdown(md) {
    const lines = String(md ?? "").split("\n");
    let html = "";
    let inList = false;
    let tableRows = [];

    function flushList() {
      if (inList) {
        html += "</ul>";
        inList = false;
      }
    }

    function flushTable() {
      if (!tableRows.length) return;
      const head = tableRows[0];
      const body = tableRows.slice(2); // skip separator row
      html += "<table><thead><tr>" + head.map((c) => `<th>${inlineMd(c)}</th>`).join("") + "</tr></thead><tbody>";
      body.forEach((row) => {
        html += "<tr>" + row.map((c) => `<td>${inlineMd(c)}</td>`).join("") + "</tr>";
      });
      html += "</tbody></table>";
      tableRows = [];
    }

    function inlineMd(text) {
      return escapeHtml(text)
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>");
    }

    for (const raw of lines) {
      const line = raw.trim();
      if (line.startsWith("|") && line.endsWith("|")) {
        flushList();
        const cells = line.slice(1, -1).split("|").map((c) => c.trim());
        tableRows.push(cells);
        continue;
      } else {
        flushTable();
      }

      if (!line) {
        flushList();
        continue;
      }

      if (line.startsWith("#### ")) {
        flushList();
        html += `<h4>${inlineMd(line.slice(5))}</h4>`;
      } else if (line.startsWith("### ")) {
        flushList();
        html += `<h3>${inlineMd(line.slice(4))}</h3>`;
      } else if (line.startsWith("- ")) {
        if (!inList) {
          html += "<ul>";
          inList = true;
        }
        html += `<li>${inlineMd(line.slice(2))}</li>`;
      } else {
        flushList();
        html += `<p>${inlineMd(line)}</p>`;
      }
    }
    flushList();
    flushTable();
    return html;
  }

  let messagesCache = [];

  async function renderAssistant() {
    const el = document.getElementById("page-assistant");
    el.innerHTML = `
      <div class="chat-layout">
        <div class="chat-topbar-actions">
          <button class="btn btn-ghost btn-sm" id="clearChatBtn" type="button">Clear Conversation</button>
        </div>
        <div class="chat-messages" id="chatMessages"></div>
        <div>
          <div class="chat-composer">
            <textarea class="chat-input" id="chatInput" rows="1" placeholder="Ask about your sales, revenue, profitability, products or customers..."></textarea>
            <button class="chat-send-btn" id="chatSendBtn" type="button" aria-label="Send message">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
            </button>
          </div>
          <div class="chat-hint">100% local Python + Pandas engine &middot; Enter to send, Shift + Enter for newline</div>
        </div>
      </div>
    `;

    // Sync history from backend
    try {
      const res = await fetch("/api/chat/history");
      if (res.ok) {
        const data = await res.json();
        messagesCache = data.history || [];
      }
    } catch (_e) {}

    renderMessages();

    const input = document.getElementById("chatInput");
    const sendBtn = document.getElementById("chatSendBtn");
    const clearBtn = document.getElementById("clearChatBtn");

    input.addEventListener("input", () => {
      input.style.height = "auto";
      input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
    });

    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage(input.value);
      }
    });

    sendBtn.addEventListener("click", () => sendMessage(input.value));
    clearBtn.addEventListener("click", async () => {
      await fetch("/api/chat/history", { method: "DELETE" });
      messagesCache = [];
      renderMessages();
      window.showToast("Conversation cleared.");
    });
  }

  function renderMessages(isLoading = false) {
    const box = document.getElementById("chatMessages");
    if (!box) return;

    if (!messagesCache.length && !isLoading) {
      box.innerHTML = `
        <div class="chat-welcome">
          <h2>Understand your business. Make smarter decisions.</h2>
          <p>Ask questions about your sales, revenue, profitability, products and customers.</p>
          <div class="prompt-grid">
            ${SUGGESTED_PROMPTS.map((p) => `<button class="prompt-chip" type="button" data-prompt="${escapeHtml(p)}">${escapeHtml(p)}</button>`).join("")}
          </div>
        </div>
      `;
      box.querySelectorAll(".prompt-chip").forEach((chip) => {
        chip.addEventListener("click", () => sendMessage(chip.dataset.prompt));
      });
      return;
    }

    let html = messagesCache.map((m) => `
      <div class="chat-row ${m.role}">
        <div class="chat-bubble">${m.role === "user" ? escapeHtml(m.content) : renderMarkdown(m.content)}</div>
      </div>
    `).join("");

    if (isLoading) {
      html += `
        <div class="chat-row assistant">
          <div class="chat-bubble"><div class="typing-dots"><span></span><span></span><span></span></div></div>
        </div>
      `;
    }

    box.innerHTML = html;
    box.scrollTop = box.scrollHeight;
  }

  async function sendMessage(rawText) {
    const text = String(rawText || "").trim();
    if (!text) return;
    const input = document.getElementById("chatInput");
    const sendBtn = document.getElementById("chatSendBtn");
    if (input) {
      input.value = "";
      input.style.height = "auto";
    }
    if (sendBtn) sendBtn.disabled = true;

    messagesCache.push({ role: "user", content: text });
    renderMessages(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      messagesCache.push({
        role: "assistant",
        content: data.content || data.error || "Unable to process request.",
      });
    } catch (_e) {
      messagesCache.push({ role: "assistant", content: "Connection error communicating with the local Flask backend." });
    }

    if (sendBtn) sendBtn.disabled = false;
    renderMessages(false);
    if (input) input.focus();
  }

  window.AssistantPage = { render: renderAssistant };
})();
