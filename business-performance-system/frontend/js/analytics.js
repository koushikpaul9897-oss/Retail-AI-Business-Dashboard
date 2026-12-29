(function () {
  function requireDataset(container) {
    if (!window.AppState.dataset || !window.AppState.dataset.loaded) {
      container.innerHTML = window.emptyDatasetHtml(
        "Upload a dataset first",
        "All analytics are calculated locally from your uploaded CSV. No mock data is displayed."
      );
      window.bindEmptyUploadBtn(container);
      return false;
    }
    return true;
  }

  function renderTable(headers, rows, numericIdx = []) {
    if (!rows.length) return `<p style="color:var(--text-muted);margin:0;">No records available.</p>`;
    return `
      <div class="table-wrap">
        <table class="data-table">
          <thead>
            <tr>${headers.map((h, i) => `<th class="${numericIdx.includes(i) ? "num-cell" : ""}">${h}</th>`).join("")}</tr>
          </thead>
          <tbody>
            ${rows.map((r) => `<tr>${r.map((val, i) => `<td class="${numericIdx.includes(i) ? "num-cell" : ""}">${val}</td>`).join("")}</tr>`).join("")}
          </tbody>
        </table>
      </div>
    `;
  }

  // 1. Sales Analytics
  async function renderSales() {
    const el = document.getElementById("page-sales");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/analytics/sales");
    const d = await res.json();
    const k = d.kpis || {};
    const c = window.ThemeManager.getChartColors();
    const monthly = d.monthly || [];
    const trends = d.trends || {};
    const fc = d.forecast || {};

    el.innerHTML = `
      <div class="section-header">
        <div>
          <h2>Sales Analytics</h2>
          <p>Daily, weekly, monthly, and yearly sales trends with statistical forecasting.</p>
        </div>
      </div>

      <div class="kpi-grid kpi-grid-4">
        <div class="kpi-card"><div class="kpi-label">Total Sales</div><div class="kpi-value">${k.total_revenue !== null ? window.fmtCurrency(k.total_revenue) : "N/A"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Total Orders</div><div class="kpi-value">${window.fmtNum(k.total_orders)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Units Sold</div><div class="kpi-value">${k.units_sold !== null ? window.fmtNum(k.units_sold) : "N/A"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Average Order Value</div><div class="kpi-value">${k.average_order_value !== null ? window.fmtCurrency(k.average_order_value) : "N/A"}</div></div>
      </div>

      <div class="card">
        <div class="card-title-row">
          <div>
            <h3 class="card-title">Monthly Sales &amp; Growth</h3>
            <p class="card-subtitle">${trends.available ? `Trend direction: <strong>${trends.direction}</strong> &middot; Overall change: <strong>${window.fmtPct(trends.overall_change_pct)}</strong> &middot; Peak: ${trends.best_month.period}` : (trends.reason || "")}</p>
          </div>
        </div>
        <div class="chart-box chart-box-tall" id="wrap-sales-monthly"><canvas id="chart-sales-monthly"></canvas></div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Monthly Breakdown</h3>
          ${renderTable(
            ["Month", "Orders", "Revenue", "MoM Growth"],
            monthly.map((m) => [m.period, window.fmtNum(m.orders), window.fmtCurrency(m.revenue), m.growth_pct !== null ? window.fmtPct(m.growth_pct) : "—"]),
            [1, 2, 3]
          )}
        </div>
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Statistical Revenue Forecast</h3>
          ${fc.available
            ? `<p style="font-size:12.5px;color:var(--text-secondary);margin:0 0 12px;">Method: ${fc.method} &middot; R² = ${fc.r2_score} (derived from ${fc.historical_months} historical months)</p>
               ${renderTable(["Forecast Month", "Predicted Revenue", "Type"], fc.predictions.map((p) => [p.period, window.fmtCurrency(p.predicted_revenue), `<span class="badge badge-low">Forecast</span>`]), [1])}
               <p style="font-size:11.5px;color:var(--text-muted);margin:10px 0 0;">${fc.disclaimer}</p>`
            : `<p style="color:var(--text-secondary);font-size:13px;margin:0;">${fc.reason || "Insufficient historical data."}</p>`}
        </div>
      </div>
    `;

    if (monthly.length) {
      const labels = monthly.map((m) => m.period);
      const actual = monthly.map((m) => m.revenue);
      const datasets = [{
        label: "Actual Revenue",
        data: actual,
        borderColor: c.primary,
        backgroundColor: c.primary,
        borderWidth: 2,
        tension: 0.25,
      }];
      if (fc.available) {
        fc.predictions.forEach((p) => labels.push(p.period));
        const fcLine = new Array(actual.length - 1).fill(null);
        fcLine.push(actual[actual.length - 1], ...fc.predictions.map((p) => p.predicted_revenue));
        datasets.push({
          label: "Forecast (Linear Trend)",
          data: fcLine,
          borderColor: c.tertiary,
          borderDash: [6, 4],
          borderWidth: 2,
          tension: 0.25,
        });
      }
      window.DashboardCharts.makeChart("chart-sales-monthly", {
        type: "line",
        data: { labels, datasets },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: c.text } } }, scales: window.DashboardCharts.baseScales(c) },
      });
    } else {
      document.getElementById("wrap-sales-monthly").innerHTML = `<p style="color:var(--text-muted);padding-top:120px;text-align:center;">Date or revenue column unavailable.</p>`;
    }
  }

  // 2. Revenue Analysis
  async function renderRevenue() {
    const el = document.getElementById("page-revenue");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/analytics/revenue");
    const d = await res.json();
    if (!d.available) {
      el.innerHTML = `<div class="empty-state"><h2>Revenue data unavailable</h2><p>${d.reason}</p></div>`;
      return;
    }
    const c = window.ThemeManager.getChartColors();

    el.innerHTML = `
      <div class="section-header"><div><h2>Revenue Analysis</h2><p>Revenue contribution by product, category, region, and customer.</p></div></div>
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Total Revenue</div><div class="kpi-value">${window.fmtCurrency(d.total_revenue)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Average Revenue</div><div class="kpi-value">${window.fmtCurrency(d.average_revenue)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Categories / Regions</div><div class="kpi-value">${(d.by_category || []).length} / ${(d.by_region || []).length}</div></div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Revenue by Category</h3>
          ${renderTable(["Category", "Revenue", "Share %", "Orders"], (d.by_category || []).map((x) => [x.name, window.fmtCurrency(x.revenue), window.fmtPct(x.revenue_share_pct), window.fmtNum(x.orders)]), [1, 2, 3])}
        </div>
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Revenue by Region</h3>
          ${renderTable(["Region", "Revenue", "Share %", "Orders"], (d.by_region || []).map((x) => [x.name, window.fmtCurrency(x.revenue), window.fmtPct(x.revenue_share_pct), window.fmtNum(x.orders)]), [1, 2, 3])}
        </div>
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:12px;">Revenue by Product</h3>
        <div class="chart-box" style="margin-bottom:16px;" id="wrap-rev-prod"><canvas id="chart-rev-prod"></canvas></div>
        ${renderTable(["Product", "Revenue", "Share %", "Units"], (d.by_product || []).map((x) => [x.name, window.fmtCurrency(x.revenue), window.fmtPct(x.revenue_share_pct), x.units !== undefined ? window.fmtNum(x.units) : "—"]), [1, 2, 3])}
      </div>
    `;

    if ((d.by_product || []).length) {
      window.DashboardCharts.makeChart("chart-rev-prod", {
        type: "bar",
        data: {
          labels: d.by_product.slice(0, 12).map((x) => x.name),
          datasets: [{ label: "Revenue", data: d.by_product.slice(0, 12).map((x) => x.revenue), backgroundColor: c.primary, borderRadius: 4 }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: window.DashboardCharts.baseScales(c) },
      });
    }
  }

  // 3. Profitability Analysis
  async function renderProfit() {
    const el = document.getElementById("page-profit");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/analytics/profit");
    const d = await res.json();
    if (!d.available) {
      el.innerHTML = `<div class="empty-state"><h2>Profitability data unavailable</h2><p>${d.reason}</p></div>`;
      return;
    }
    const c = window.ThemeManager.getChartColors();

    el.innerHTML = `
      <div class="section-header"><div><h2>Profitability Analysis</h2><p>Margins, profit distribution, and loss-making product detection.</p></div></div>
      <div class="kpi-grid kpi-grid-4">
        <div class="kpi-card"><div class="kpi-label">Total Profit</div><div class="kpi-value">${window.fmtCurrency(d.total_profit)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Profit Margin</div><div class="kpi-value">${d.profit_margin_pct !== null ? window.fmtPct(d.profit_margin_pct) : "N/A"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Average Profit</div><div class="kpi-value">${window.fmtCurrency(d.average_profit)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Loss-Making Products</div><div class="kpi-value">${(d.loss_making_products || []).length}</div></div>
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:12px;">Profit by Product</h3>
        <div class="chart-box" id="wrap-prof-prod"><canvas id="chart-prof-prod"></canvas></div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Highest-Profit Products</h3>
          ${renderTable(["Product", "Profit", "Margin %"], (d.highest_profit_products || []).map((x) => [x.name, window.fmtCurrency(x.profit), x.margin_pct !== null ? window.fmtPct(x.margin_pct) : "—"]), [1, 2])}
        </div>
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Lowest-Profit Products</h3>
          ${renderTable(["Product", "Profit", "Margin %"], (d.lowest_profit_products || []).map((x) => [x.name, window.fmtCurrency(x.profit), x.margin_pct !== null ? window.fmtPct(x.margin_pct) : "—"]), [1, 2])}
        </div>
      </div>
    `;

    if ((d.by_product || []).length) {
      window.DashboardCharts.makeChart("chart-prof-prod", {
        type: "bar",
        data: {
          labels: d.by_product.slice(0, 12).map((x) => x.name),
          datasets: [{
            label: "Profit",
            data: d.by_product.slice(0, 12).map((x) => x.profit),
            backgroundColor: d.by_product.slice(0, 12).map((x) => x.profit < 0 ? c.tertiary : c.primary),
            borderRadius: 4,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: window.DashboardCharts.baseScales(c) },
      });
    }
  }

  // 4. Product Performance
  async function renderProducts() {
    const el = document.getElementById("page-products");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/analytics/products");
    const d = await res.json();
    if (!d.available) {
      el.innerHTML = `<div class="empty-state"><h2>Product data unavailable</h2><p>${d.reason}</p></div>`;
      return;
    }

    el.innerHTML = `
      <div class="section-header"><div><h2>Product Performance</h2><p>Rankings, contribution percentages, and underperforming product alerts.</p></div></div>
      <div class="card">
        <h3 class="card-title" style="margin-bottom:12px;">Full Product Ranking (${d.total_products} products)</h3>
        ${renderTable(
          ["Rank", "Product", "Orders", "Units", "Revenue", "Rev Share", "Profit", "Margin"],
          (d.products || []).map((p) => [
            `#${p.rank}`,
            `<strong>${p.name}</strong>`,
            window.fmtNum(p.orders),
            p.units !== undefined ? window.fmtNum(p.units) : "—",
            p.revenue !== undefined ? window.fmtCurrency(p.revenue) : "—",
            p.revenue_share_pct !== undefined ? window.fmtPct(p.revenue_share_pct) : "—",
            p.profit !== undefined ? window.fmtCurrency(p.profit) : "—",
            p.margin_pct !== undefined && p.margin_pct !== null ? window.fmtPct(p.margin_pct) : "—",
          ]),
          [2, 3, 4, 5, 6, 7]
        )}
      </div>

      <div class="card">
        <h3 class="card-title" style="margin-bottom:12px;">Underperforming Products</h3>
        ${renderTable(
          ["Product", "Revenue", "Share %", "Profit"],
          (d.underperforming || []).map((p) => [
            p.name,
            p.revenue !== undefined ? window.fmtCurrency(p.revenue) : "—",
            p.revenue_share_pct !== undefined ? window.fmtPct(p.revenue_share_pct) : "—",
            p.profit !== undefined ? window.fmtCurrency(p.profit) : "—",
          ]),
          [1, 2, 3]
        )}
      </div>
    `;
  }

  // 5. Customer Insights
  async function renderCustomers() {
    const el = document.getElementById("page-customers");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/analytics/customers");
    const d = await res.json();
    if (!d.available) {
      el.innerHTML = `<div class="empty-state"><h2>Customer data unavailable</h2><p>${d.reason}</p></div>`;
      return;
    }

    if (d.mode === "aggregate") {
      el.innerHTML = `
        <div class="section-header"><div><h2>Customer Insights</h2><p>${d.note}</p></div></div>
        <div class="kpi-grid kpi-grid-4">
          <div class="kpi-card"><div class="kpi-label">Customers Start</div><div class="kpi-value">${window.fmtNum(d.customers_start)}</div></div>
          <div class="kpi-card"><div class="kpi-label">New Customers</div><div class="kpi-value">${window.fmtNum(d.customers_new)}</div></div>
          <div class="kpi-card"><div class="kpi-label">Customers End</div><div class="kpi-value">${window.fmtNum(d.customers_end)}</div></div>
          <div class="kpi-card"><div class="kpi-label">Retention Rate</div><div class="kpi-value">${d.retention_pct !== null ? window.fmtPct(d.retention_pct) : "N/A"}</div></div>
        </div>
      `;
      return;
    }

    el.innerHTML = `
      <div class="section-header"><div><h2>Customer Insights</h2><p>Unique buyers, repeat rates, spending averages, and segmentation.</p></div></div>
      <div class="kpi-grid kpi-grid-4">
        <div class="kpi-card"><div class="kpi-label">Unique Customers</div><div class="kpi-value">${window.fmtNum(d.unique_customers)}</div></div>
        <div class="kpi-card"><div class="kpi-label">Repeat Customers</div><div class="kpi-value">${window.fmtNum(d.repeat_customers)}</div><div class="kpi-sub">${window.fmtPct(d.repeat_rate_pct)} repeat rate</div></div>
        <div class="kpi-card"><div class="kpi-label">Avg Spend</div><div class="kpi-value">${d.avg_customer_spend !== null ? window.fmtCurrency(d.avg_customer_spend) : "N/A"}</div></div>
        <div class="kpi-card"><div class="kpi-label">Avg Purchase Freq</div><div class="kpi-value">${d.avg_purchase_frequency}</div><div class="kpi-sub">Orders per customer</div></div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Top Customers</h3>
          ${renderTable(["Customer", "Orders", "Total Spend", "Share %"], (d.top_customers || []).map((x) => [x.customer, window.fmtNum(x.orders), x.total_spend !== null ? window.fmtCurrency(x.total_spend) : "—", x.contribution_pct !== null ? window.fmtPct(x.contribution_pct) : "—"]), [1, 2, 3])}
        </div>
        <div class="card">
          <h3 class="card-title" style="margin-bottom:12px;">Customer Segments</h3>
          ${renderTable(["Segment", "Customers"], (d.segments || []).map((s) => [s.segment, window.fmtNum(s.customers)]), [1])}
        </div>
      </div>
    `;
  }

  // 6. Business Insights
  async function renderInsights() {
    const el = document.getElementById("page-insights");
    if (!requireDataset(el)) return;
    const res = await fetch("/api/insights");
    const data = await res.json();
    const ins = data.insights || {};

    const block = (title, items, badgeKey) => `
      <div class="card">
        <h3 class="card-title" style="margin-bottom:12px;">${title} (${(items || []).length})</h3>
        <div class="insight-list">
          ${(items || []).map((i) => `
            <div class="insight-item">
              <div class="insight-item-head">
                <span class="insight-item-title">${i.title}</span>
                ${badgeKey && i[badgeKey] ? `<span class="badge badge-${String(i[badgeKey]).toLowerCase()}">${i[badgeKey]}</span>` : ""}
              </div>
              <p class="insight-item-detail">${i.detail}</p>
            </div>
          `).join("") || `<p style="color:var(--text-muted);margin:0;">None triggered in current dataset.</p>`}
        </div>
      </div>
    `;

    el.innerHTML = `
      <div class="section-header"><div><h2>Business Insights</h2><p>Every insight, risk, opportunity, and recommendation is derived directly from Pandas calculations.</p></div></div>
      ${block("Key Highlights", ins.highlights, "category")}
      ${block("Business Risks", ins.risks, "severity")}
      ${block("Growth Opportunities", ins.opportunities, null)}
      ${block("Strategic Recommendations", ins.recommendations, "priority")}
    `;
  }

  // 7. Reports & Exports
  async function renderReports() {
    const el = document.getElementById("page-reports");
    if (!requireDataset(el)) return;

    const cards = [
      { title: "Complete PDF Business Report", desc: "Executive summary, dataset overview, sales, revenue, profit, products, customers, risks, opportunities, and recommendations.", fmt: "pdf", type: "full" },
      { title: "Product Performance CSV", desc: "Export ranked products with revenue, share %, units sold, profit, and margin.", fmt: "csv", type: "products" },
      { title: "Monthly Trends CSV", desc: "Export monthly revenue, orders, profit, and month-over-month growth rates.", fmt: "csv", type: "monthly" },
      { title: "Regional Breakdown CSV", desc: "Export revenue, orders, and share percentages grouped by region.", fmt: "csv", type: "regions" },
      { title: "Category Breakdown CSV", desc: "Export revenue, orders, and profitability grouped by category.", fmt: "csv", type: "categories" },
      { title: "Customer Summary CSV", desc: "Export top customers, order counts, spend, and contribution percentages.", fmt: "csv", type: "customers" },
    ];

    el.innerHTML = `
      <div class="section-header"><div><h2>Reports &amp; Exports</h2><p>Generate downloadable PDF reports and CSV analytical summaries locally.</p></div></div>
      <div class="report-grid">
        ${cards.map((c, idx) => `
          <div class="report-card">
            <div>
              <h3>${c.title}</h3>
              <p>${c.desc}</p>
            </div>
            <div>
              <button class="btn ${idx === 0 ? "btn-primary" : "btn-secondary"} btn-sm report-gen-btn" data-fmt="${c.fmt}" data-type="${c.type}" type="button">
                Generate &amp; Download ${c.fmt.toUpperCase()}
              </button>
            </div>
          </div>
        `).join("")}
      </div>
    `;

    el.querySelectorAll(".report-gen-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const origText = btn.textContent;
        btn.disabled = true;
        btn.textContent = "Generating...";
        const res = await fetch("/api/reports/generate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ format: btn.dataset.fmt, type: btn.dataset.type }),
        });
        const data = await res.json();
        btn.disabled = false;
        btn.textContent = origText;
        if (res.ok && data.download_url) {
          window.showToast(`Ready: ${data.filename}`);
          const a = document.createElement("a");
          a.href = data.download_url;
          a.download = data.filename;
          document.body.appendChild(a);
          a.click();
          a.remove();
        } else {
          window.showToast(data.error || "Could not generate report.");
        }
      });
    });
  }

  window.AnalyticsPages = {
    sales: renderSales,
    revenue: renderRevenue,
    profit: renderProfit,
    products: renderProducts,
    customers: renderCustomers,
    insights: renderInsights,
    reports: renderReports,
  };
})();
