(function () {
  const chartInstances = {};

  function destroyChart(id) {
    if (chartInstances[id]) {
      chartInstances[id].destroy();
      delete chartInstances[id];
    }
  }

  function destroyAllCharts() {
    Object.keys(chartInstances).forEach(destroyChart);
  }

  function makeChart(canvasId, config) {
    destroyChart(canvasId);
    const canvas = document.getElementById(canvasId);
    if (!canvas || typeof Chart === "undefined") return;
    chartInstances[canvasId] = new Chart(canvas, config);
  }

  function baseScales(c, horizontal = false) {
    const grid = { color: c.grid, drawBorder: false };
    const ticks = { color: c.text, font: { size: 11, family: "Inter, sans-serif" } };
    if (horizontal) {
      return {
        x: { grid, ticks, beginAtZero: true },
        y: { grid: { display: false }, ticks },
      };
    }
    return {
      x: { grid: { display: false }, ticks },
      y: { grid, ticks, beginAtZero: true },
    };
  }

  async function renderOverview() {
    const container = document.getElementById("page-overview");
    if (!window.AppState.dataset || !window.AppState.dataset.loaded) {
      container.innerHTML = window.emptyDatasetHtml(
        "No dataset uploaded yet",
        "Upload a business sales CSV file to generate real-time KPIs, trend charts, profitability analysis, and grounded strategic insights."
      );
      window.bindEmptyUploadBtn(container);
      return;
    }

    container.innerHTML = `<p style="color:var(--text-muted);">Loading dashboard analytics...</p>`;
    const [sumRes, chartRes, insRes] = await Promise.all([
      fetch("/api/dashboard/summary"),
      fetch("/api/dashboard/charts"),
      fetch("/api/insights"),
    ]);

    if (!sumRes.ok) {
      container.innerHTML = window.emptyDatasetHtml("Unable to load dashboard", "Please upload a valid CSV dataset.");
      window.bindEmptyUploadBtn(container);
      return;
    }

    const summary = await sumRes.json();
    const charts = (await chartRes.json()).charts || {};
    const insights = (await insRes.json()).insights || {};
    const k = summary.kpis || {};
    const c = window.ThemeManager.getChartColors();

    container.innerHTML = `
      <div class="section-header">
        <div>
          <h2>Executive Overview</h2>
          <p>${summary.filename ? `Source: ${summary.filename}` : ""}${k.date_range ? ` &middot; ${k.date_range.start} to ${k.date_range.end}` : ""}</p>
        </div>
        <button class="btn btn-secondary btn-sm" id="overviewAskBtn" type="button">Ask AI Assistant</button>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <div class="kpi-label">Total Revenue</div>
          <div class="kpi-value">${k.total_revenue !== null ? window.fmtCurrency(k.total_revenue) : "N/A"}</div>
          <div class="kpi-sub">${k.average_revenue !== null ? `Avg ${window.fmtCurrency(k.average_revenue)} / record` : "Revenue column missing"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Total Profit</div>
          <div class="kpi-value">${k.total_profit !== null ? window.fmtCurrency(k.total_profit) : "N/A"}</div>
          <div class="kpi-sub">${k.average_profit !== null ? `Avg ${window.fmtCurrency(k.average_profit)} / record` : "Profit column missing"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Total Orders</div>
          <div class="kpi-value">${window.fmtNum(k.total_orders)}</div>
          <div class="kpi-sub">${k.unique_customers !== null ? `${window.fmtNum(k.unique_customers)} unique customers` : "Distinct records / order IDs"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Units Sold</div>
          <div class="kpi-value">${k.units_sold !== null ? window.fmtNum(k.units_sold) : "N/A"}</div>
          <div class="kpi-sub">${k.units_sold !== null ? "Total quantity moved" : "Quantity column missing"}</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Average Order Value</div>
          <div class="kpi-value">${k.average_order_value !== null ? window.fmtCurrency(k.average_order_value) : "N/A"}</div>
          <div class="kpi-sub">Total revenue &divide; total orders</div>
        </div>
        <div class="kpi-card">
          <div class="kpi-label">Profit Margin</div>
          <div class="kpi-value">${k.profit_margin_pct !== null ? window.fmtPct(k.profit_margin_pct) : "N/A"}</div>
          <div class="kpi-sub">Total profit &divide; total revenue</div>
        </div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Revenue Over Time</h3><p class="card-subtitle">Monthly aggregated revenue</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-rev"><canvas id="chart-ov-rev"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Monthly Sales</h3><p class="card-subtitle">Monthly order count</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-sales"><canvas id="chart-ov-sales"></canvas></div>
        </div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Top 10 Products</h3><p class="card-subtitle">Ranked by revenue</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-prod"><canvas id="chart-ov-prod"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Profit vs Revenue</h3><p class="card-subtitle">Top products comparison</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-pvr"><canvas id="chart-ov-pvr"></canvas></div>
        </div>
      </div>

      <div class="card-grid-2">
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Sales by Category</h3><p class="card-subtitle">Revenue share across categories</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-cat"><canvas id="chart-ov-cat"></canvas></div>
        </div>
        <div class="card">
          <div class="card-title-row">
            <div><h3 class="card-title">Regional Sales Distribution</h3><p class="card-subtitle">Revenue by region</p></div>
          </div>
          <div class="chart-box" id="wrap-ov-reg"><canvas id="chart-ov-reg"></canvas></div>
        </div>
      </div>

      <div class="card">
        <div class="card-title-row">
          <div><h3 class="card-title">Automated Business Insights</h3><p class="card-subtitle">Grounded in calculated Pandas metrics</p></div>
          <button class="btn btn-ghost btn-sm" id="overviewInsightsBtn" type="button">View all &rarr;</button>
        </div>
        <div class="insight-list">
          ${[...(insights.highlights || []).slice(0, 3), ...(insights.risks || []).slice(0, 2)].map((item) => `
            <div class="insight-item">
              <div class="insight-item-head">
                <span class="insight-item-title">${item.title}</span>
                ${item.severity ? `<span class="badge badge-${item.severity.toLowerCase()}">${item.severity}</span>` : `<span class="badge badge-low">${item.category || "Insight"}</span>`}
              </div>
              <p class="insight-item-detail">${item.detail}</p>
            </div>
          `).join("") || `<p style="color:var(--text-muted);margin:0;">No insights generated yet.</p>`}
        </div>
      </div>
    `;

    document.getElementById("overviewAskBtn").addEventListener("click", () => window.navigateTo("assistant"));
    document.getElementById("overviewInsightsBtn").addEventListener("click", () => window.navigateTo("insights"));

    // Draw charts strictly when data exists
    const monthly = charts.revenue_over_time || [];
    if (monthly.length) {
      makeChart("chart-ov-rev", {
        type: "line",
        data: {
          labels: monthly.map((m) => m.period),
          datasets: [{
            label: "Revenue",
            data: monthly.map((m) => m.revenue),
            borderColor: c.primary,
            backgroundColor: c.muted,
            borderWidth: 2,
            tension: 0.3,
            pointRadius: 3,
            pointBackgroundColor: c.primary,
            fill: false,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: baseScales(c) },
      });

      makeChart("chart-ov-sales", {
        type: "bar",
        data: {
          labels: monthly.map((m) => m.period),
          datasets: [{
            label: "Orders",
            data: monthly.map((m) => m.orders),
            backgroundColor: c.primary,
            borderRadius: 4,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: baseScales(c) },
      });
    } else {
      document.getElementById("wrap-ov-rev").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Date or revenue column unavailable.</p>`;
      document.getElementById("wrap-ov-sales").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Date column unavailable.</p>`;
    }

    const prods = charts.top_products || [];
    if (prods.length) {
      makeChart("chart-ov-prod", {
        type: "bar",
        data: {
          labels: prods.map((p) => p.name),
          datasets: [{
            label: "Revenue",
            data: prods.map((p) => p.revenue ?? p.orders),
            backgroundColor: c.primary,
            borderRadius: 4,
          }],
        },
        options: { indexAxis: "y", responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: baseScales(c, true) },
      });

      if (prods.some((p) => p.profit !== undefined && p.profit !== null)) {
        makeChart("chart-ov-pvr", {
          type: "bar",
          data: {
            labels: prods.map((p) => p.name),
            datasets: [
              { label: "Revenue", data: prods.map((p) => p.revenue), backgroundColor: c.primary, borderRadius: 3 },
              { label: "Profit", data: prods.map((p) => p.profit), backgroundColor: c.tertiary, borderRadius: 3 },
            ],
          },
          options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { labels: { color: c.text, boxWidth: 10 } } }, scales: baseScales(c) },
        });
      } else {
        document.getElementById("wrap-ov-pvr").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Profit column unavailable.</p>`;
      }
    } else {
      document.getElementById("wrap-ov-prod").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Product column unavailable.</p>`;
      document.getElementById("wrap-ov-pvr").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Product or profit column unavailable.</p>`;
    }

    const cats = charts.sales_by_category || [];
    if (cats.length) {
      makeChart("chart-ov-cat", {
        type: "doughnut",
        data: {
          labels: cats.map((x) => x.name),
          datasets: [{
            data: cats.map((x) => x.revenue ?? x.orders),
            backgroundColor: c.palette,
            borderWidth: 1,
            borderColor: c.muted,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { color: c.text, boxWidth: 10 } } } },
      });
    } else {
      document.getElementById("wrap-ov-cat").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Category column unavailable.</p>`;
    }

    const regs = charts.regional_distribution || [];
    if (regs.length) {
      makeChart("chart-ov-reg", {
        type: "bar",
        data: {
          labels: regs.map((x) => x.name),
          datasets: [{
            label: "Revenue",
            data: regs.map((x) => x.revenue ?? x.orders),
            backgroundColor: c.secondary,
            borderRadius: 4,
          }],
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: baseScales(c) },
      });
    } else {
      document.getElementById("wrap-ov-reg").innerHTML = `<p style="color:var(--text-muted);padding-top:90px;text-align:center;">Region column unavailable.</p>`;
    }
  }

  window.DashboardCharts = { makeChart, destroyAllCharts, baseScales };
  window.OverviewPage = { render: renderOverview };
})();
