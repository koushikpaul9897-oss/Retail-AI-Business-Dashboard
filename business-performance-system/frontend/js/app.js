(function () {
  window.AppState = {
    currentPage: "overview",
    dataset: { loaded: false },
    schemaOptions: [],
    currency: localStorage.getItem("meridian_bi_currency") || "₹",
  };

  const PAGE_TITLES = {
    overview: "Overview",
    upload: "Upload Dataset",
    sales: "Sales Analytics",
    revenue: "Revenue Analysis",
    profit: "Profitability Analysis",
    products: "Product Performance",
    customers: "Customer Insights",
    insights: "Business Insights",
    assistant: "AI Business Assistant",
    reports: "Reports & Exports",
  };

  window.fmtCurrency = function (val) {
    if (val === null || val === undefined || isNaN(val)) return "N/A";
    const num = Number(val);
    const sign = num < 0 ? "-" : "";
    return `${sign}${window.AppState.currency}${Math.abs(num).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
  };

  window.fmtNum = function (val) {
    if (val === null || val === undefined || isNaN(val)) return "N/A";
    return Number(val).toLocaleString(undefined, { maximumFractionDigits: 0 });
  };

  window.fmtPct = function (val) {
    if (val === null || val === undefined || isNaN(val)) return "N/A";
    return `${Number(val).toFixed(2)}%`;
  };

  window.showToast = function (msg) {
    const c = document.getElementById("toastContainer");
    const el = document.createElement("div");
    el.className = "toast";
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => el.remove(), 3200);
  };

  window.emptyDatasetHtml = function (title, subtitle) {
    return `
      <div class="empty-state">
        <svg viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>
        <h2>${title}</h2>
        <p>${subtitle}</p>
        <button class="btn btn-primary empty-upload-trigger" type="button">Upload CSV Dataset</button>
      </div>
    `;
  };

  window.bindEmptyUploadBtn = function (container) {
    const btn = container.querySelector(".empty-upload-trigger");
    if (btn) btn.addEventListener("click", () => window.navigateTo("upload"));
  };

  window.refreshAppState = async function () {
    try {
      const res = await fetch("/api/dataset");
      const data = await res.json();
      window.AppState.dataset = data;
      window.AppState.schemaOptions = data.schema_options || [];
      const pill = document.getElementById("datasetPill");
      if (pill) {
        pill.textContent = data.loaded ? `${data.filename} (${data.rows} rows)` : "No dataset loaded";
      }
      // Show Analytics & Intelligence sidebar sections only after a CSV is uploaded
      const gatedNav = document.getElementById("datasetGatedNav");
      if (gatedNav) {
        gatedNav.hidden = !data.loaded;
      }
      if (!data.loaded && !["overview", "upload"].includes(window.AppState.currentPage)) {
        window.navigateTo("overview");
      }
    } catch (_e) {}
  };

  function renderCurrentPage() {
    window.DashboardCharts.destroyAllCharts();
    const p = window.AppState.currentPage;
    if (p === "overview") return window.OverviewPage.render();
    if (p === "upload") return window.UploadPage.render();
    if (p === "assistant") return window.AssistantPage.render();
    if (window.AnalyticsPages[p]) return window.AnalyticsPages[p]();
  }

  window.navigateTo = function (page) {
    if (!PAGE_TITLES[page]) return;
    // Enforce dataset requirement for gated pages
    const hasData = window.AppState.dataset && window.AppState.dataset.loaded;
    if (!hasData && !["overview", "upload"].includes(page)) {
      page = "upload";
    }
    window.AppState.currentPage = page;
    document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.page === page));
    document.querySelectorAll(".page-section").forEach((s) => s.classList.toggle("active", s.id === `page-${page}`));
    document.getElementById("pageTitle").textContent = PAGE_TITLES[page];
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sidebarOverlay").classList.remove("open");
    renderCurrentPage();
  };

  function initSettingsModal() {
    const modal = document.getElementById("settingsModal");
    const openBtn = document.getElementById("settingsBtn");
    const closeBtn = document.getElementById("closeSettingsBtn");
    const cancelBtn = document.getElementById("cancelSettingsBtn");
    const saveBtn = document.getElementById("saveSettingsBtn");
    const select = document.getElementById("currencySelect");

    const close = () => { modal.hidden = true; };
    openBtn.addEventListener("click", () => {
      select.value = window.AppState.currency;
      modal.hidden = false;
    });
    closeBtn.addEventListener("click", close);
    cancelBtn.addEventListener("click", close);
    modal.addEventListener("click", (e) => { if (e.target === modal) close(); });

    saveBtn.addEventListener("click", async () => {
      window.AppState.currency = select.value;
      localStorage.setItem("meridian_bi_currency", select.value);
      await fetch("/api/reports/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ currency_symbol: select.value }),
      });
      close();
      window.showToast("Settings saved.");
      renderCurrentPage();
    });
  }

  document.addEventListener("DOMContentLoaded", async () => {
    window.ThemeManager.initTheme();
    initSettingsModal();

    document.querySelectorAll(".nav-item").forEach((btn) => {
      btn.addEventListener("click", () => window.navigateTo(btn.dataset.page));
    });
    document.getElementById("topbarUploadBtn").addEventListener("click", () => window.navigateTo("upload"));

    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    document.getElementById("mobileMenuBtn").addEventListener("click", () => {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    overlay.addEventListener("click", () => {
      sidebar.classList.remove("open");
      overlay.classList.remove("open");
    });

    // Re-render charts on theme change
    window.addEventListener("themechange", () => {
      if (["overview", "sales", "revenue", "profit"].includes(window.AppState.currentPage)) {
        renderCurrentPage();
      }
    });

    await window.refreshAppState();
    window.navigateTo("overview");
  });
})();
