<div align="center">

<img src="business-performance-system/frontend/assets/strata-logo.svg" width="84" height="84" alt="Strata Logo" />

# Strata

### Business Performance Analysis &amp; Decision Support System

**Turn any sales CSV into executive KPIs, forecasts, strategic insights, PDF reports, and verified natural-language answers — 100% locally.**

<p>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-4F46E5?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+" /></a>
  <a href="https://flask.palletsprojects.com/"><img src="https://img.shields.io/badge/Flask-3.x-0EA5E9?style=for-the-badge&logo=flask&logoColor=white" alt="Flask 3.x" /></a>
  <a href="https://pandas.pydata.org/"><img src="https://img.shields.io/badge/Pandas-Analytical%20Engine-10B981?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas" /></a>
  <a href="https://scikit-learn.org/"><img src="https://img.shields.io/badge/Scikit--learn-Local%20ML-F59E0B?style=for-the-badge&logo=scikit-learn&logoColor=white" alt="Scikit-learn" /></a>
  <a href="https://www.chartjs.org/"><img src="https://img.shields.io/badge/Chart.js-4.x-8B5CF6?style=for-the-badge&logo=chartdotjs&logoColor=white" alt="Chart.js" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0F172A?style=for-the-badge" alt="MIT License" /></a>
</p>

<p>
  <a href="#-why-strata">Why Strata</a> &bull;
  <a href="#-architecture">Architecture</a> &bull;
  <a href="#-features">Features</a> &bull;
  <a href="#-ai-business-assistant">Assistant</a> &bull;
  <a href="#-quick-start">Quick Start</a> &bull;
  <a href="#-api-reference">API</a> &bull;
  <a href="#-testing">Testing</a>
</p>

</div>

---


## ✨ Why Strata

  Most "AI dashboards" pipe sensitive business data to third-party LLM APIs and hallucinate numbers. **Strata** takes the opposite approach: **Python &amp; Pandas are the brain** — every KPI, chart, insight, report, and chatbot reply is deterministically calculated on your own machine.

| Capability                                      |           Strata            |   Typical Cloud AI BI    |
| :---------------------------------------------- | :-------------------------: | :----------------------: |
| **External AI APIs (OpenAI / Gemini / Claude)** |    ❌ None (0 API calls)    |       ✅ Required        |
| **Mandatory Database Setup**                    | ❌ None (MongoDB optional)  |       ✅ Required        |
| **Data Privacy**                                |        🔒 100% Local        | ☁️ Uploaded to 3rd party |
| **Zero Hallucinated Metrics**                   | ✅ Strictly Pandas-verified |   ⚠️ LLM-approximated    |
| **Cost to Run**                                 |       💸 Free forever       | 💳 Per-token / SaaS fee  |

---

## 🏗 Architecture

```mermaid
flowchart LR
    subgraph Client["Frontend (Vanilla JS + Chart.js)"]
        L["Landing Page (/)"]
        W["Workspace (/app)"]
        T["Light / Dark Theme Engine"]
    end

    subgraph API["Flask REST API"]
        R1["/api/upload & /api/dataset"]
        R2["/api/dashboard & /api/analytics"]
        R3["/api/insights"]
        R4["/api/chat"]
        R5["/api/reports"]
    end

    subgraph Core["Python Analytical Engine"]
        CM["column_mapper.py<br/>(Fuzzy + Type Detection)"]
        CP["csv_processor.py<br/>(Clean + Validate)"]
        AE["analytics_engine.py<br/>(Pandas + NumPy + OLS)"]
        IG["insight_generator.py<br/>(Risks & Opportunities)"]
        CB["chatbot_engine.py<br/>(TF-IDF + Regex + Context)"]
        RG["report_generator.py<br/>(ReportLab PDF + CSV)"]
    end

    L -->|"Get Started"| W
    W --> R1 & R2 & R3 & R4 & R5
    R1 --> CP --> CM
    R2 --> AE
    R3 --> IG
    R4 --> CB --> AE
    R5 --> RG --> AE
```

---

## 🚀 Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h4>🎨 Interactive Landing Page &amp; Workspace</h4>
      <ul>
        <li>Animated Slate + Indigo SaaS landing page (<code>/</code>) with switchable <strong>Overview</strong>, <strong>Forecast</strong>, and <strong>Assistant</strong> preview tabs.</li>
        <li>Full <strong>Light &amp; Dark Mode</strong> persisted via <code>localStorage</code> with adaptive Chart.js palettes.</li>
        <li><strong>Progressive sidebar gating:</strong> until a CSV is uploaded, only <em>Overview</em>, <em>Upload Dataset</em>, <em>Dark Mode</em>, and <em>Settings</em> are shown.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>📥 Intelligent CSV Ingestion</h4>
      <ul>
        <li>Drag-and-drop upload with live progress bar and strict file validation (<code>.csv</code>, max 25 MB).</li>
        <li>Detects empty rows, exact duplicates, missing cells, invalid dates, and invalid numbers.</li>
        <li>Auto-maps varied column names (e.g. <code>Total Amount → revenue</code>, <code>Item Quantity → quantity</code>) with manual override UI and 20-row preview.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h4>📊 Complete Analytics Suite</h4>
      <ul>
        <li><strong>Sales:</strong> Daily, weekly, monthly, yearly buckets, anomaly detection &amp; linear-regression forecast (≥ 4 months).</li>
        <li><strong>Revenue:</strong> Shares by product, category, region, and customer.</li>
        <li><strong>Profitability:</strong> Margins, top/bottom performers &amp; loss-making product alerts.</li>
        <li><strong>Products &amp; Customers:</strong> Rankings, underperformers, repeat rate &amp; quartile segments.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h4>💡 Insights &amp; Exports</h4>
      <ul>
        <li>Automated highlights, concentration risks, thin-margin alerts, high-margin opportunities &amp; prioritized recommendations.</li>
        <li>One-click <strong>ReportLab PDF</strong> executive reports (10 structured sections).</li>
        <li>Instant <strong>CSV exports</strong> for products, monthly trends, regions, categories &amp; customers.</li>
      </ul>
    </td>
  </tr>
</table>

---

## 🤖 AI Business Assistant

A Claude/Gemini-inspired conversational interface powered **100% locally** by Python, Pandas, Regex, fuzzy matching, and Scikit-learn TF-IDF — with zero external API calls.

```mermaid
sequenceDiagram
    actor User
    participant UI as Chat UI
    participant IC as intent_classifier.py
    participant QP as query_processor.py
    participant RG as response_generator.py
    participant PD as Pandas Store

    User->>UI: "Which product generated the highest revenue?"
    UI->>IC: TF-IDF + Regex intent classification
    IC-->>QP: intent = top_product_revenue
    QP->>PD: Group & sort revenue by product
    PD-->>QP: Verified ranking + context saved
    QP-->>RG: Structured result payload
    RG-->>UI: Markdown summary + table

    User->>UI: "Compare it with the second-best product."
    UI->>IC: Context-aware follow-up detection
    IC-->>QP: intent = compare_products (uses BusinessContext)
    QP->>PD: Compute exact deltas (A − B)
    PD-->>RG: Comparison payload
    RG-->>UI: Verified side-by-side comparison table
```

<details>
<summary><b>💬 Example Supported Prompts (click to expand)</b></summary>

<br>

- `What is my total revenue?`
- `How much profit did I make?`
- `Which product sells the most?`
- `Which product generated the highest revenue?` → followed by `How much?` → `Compare it with the second-best product.`
- `Which region performs best?`
- `What was my best-performing month?`
- `Which products are underperforming?`
- `What is my average order value?`
- `Show my monthly sales trends.`
- `Identify business risks.`
- `What are my biggest growth opportunities?`
- `Give me a complete business performance report.`

> Out-of-scope questions (e.g., weather, trivia) are politely rejected with a clear domain guardrail message. Context is automatically wiped whenever a dataset is replaced or deleted.

</details>

---

## ⚡ Quick Start

### 1. Clone &amp; Install

```bash
git clone https://github.com/<your-username>/Retail-AI-Business-Dashboard.git
cd Retail-AI-Business-Dashboard/business-performance-system

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Locally

```bash
python app.py
```

Open **http://127.0.0.1:5000** → click **Get Started** → upload `demo_sales_data.csv` (235 orders, 12 months, 16 auto-mapped columns, 4 regions, 18 customers, and 1 deliberately loss-making product to showcase risk alerts).


<details>
<summary><b>⚙️ Optional Environment Variables (<code>.env.example</code>)</b></summary>

<br>

```env
FLASK_ENV=development
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
MAX_UPLOAD_MB=25
CURRENCY_SYMBOL=₹
# Optional future MongoDB connection (not required)
# MONGODB_URI=mongodb://localhost:27017/business_performance
```

</details>

---


## 📡 API Reference

<details>
<summary><b>View all Flask REST endpoints (click to expand)</b></summary>

<br>

| Method   | Endpoint                       | Description                                                |
| :------- | :----------------------------- | :--------------------------------------------------------- |
| `GET`    | `/api/health`                  | Health check &amp; engine metadata                         |
| `POST`   | `/api/upload`                  | Upload CSV, run validation &amp; auto column mapping       |
| `GET`    | `/api/dataset`                 | Active dataset metadata, mappings &amp; validation summary |
| `GET`    | `/api/dataset/preview`         | Preview first 20 raw records (`?limit=20`)                 |
| `POST`   | `/api/dataset/mapping`         | Apply manual column mapping override                       |
| `DELETE` | `/api/dataset`                 | Delete active dataset &amp; reset chat context             |
| `GET`    | `/api/dashboard/summary`       | Headline KPI metrics                                       |
| `GET`    | `/api/dashboard/charts`        | Consolidated Chart.js payloads                             |
| `GET`    | `/api/analytics/sales`         | Daily/weekly/monthly/yearly sales, trends &amp; forecast   |
| `GET`    | `/api/analytics/revenue`       | Revenue by product, category, region &amp; customer        |
| `GET`    | `/api/analytics/profit`        | Profit totals, margins &amp; loss-making products          |
| `GET`    | `/api/analytics/products`      | Full product rankings &amp; underperforming alerts         |
| `GET`    | `/api/analytics/customers`     | Individual or cohort customer analytics                    |
| `GET`    | `/api/insights`                | Highlights, risks, opportunities &amp; recommendations     |
| `POST`   | `/api/chat`                    | Query the local conversational BI engine                   |
| `GET`    | `/api/chat/history`            | Retrieve current dataset conversation history              |
| `DELETE` | `/api/chat/history`            | Clear conversation history &amp; context                   |
| `POST`   | `/api/reports/generate`        | Generate PDF or CSV export                                 |
| `GET`    | `/api/reports/download/<file>` | Download generated report (path-traversal protected)       |
| `POST`   | `/api/reports/settings`        | Update active currency symbol                              |

</details>

<details>
<summary><b>📋 Supported Canonical CSV Schema &amp; Auto-Detection (click to expand)</b></summary>

<br>

Strata recognizes flexible column names across different CSV exports — for example:

- **Order ID:** `Order ID`, `Invoice No`, `Transaction ID`, `Receipt ID`
- **Order Date:** `Order Date`, `Date`, `Month`, `Sale Date`, `Invoice Date`
- **Product Name:** `Product Name`, `Product`, `Item Name`, `SKU`
- **Product Category:** `Product Category`, `Category`, `Department`, `Segment`
- **Quantity:** `Quantity`, `Qty`, `Item Quantity`, `Units Sold`, `Volume`
- **Unit Price / Cost:** `Unit Price`, `Selling Price`, `Unit Cost`, `COGS`
- **Revenue / Sales:** `Revenue`, `Total Amount`, `Net Sales`, `Order Total`
- **Profit / Cost:** `Profit`, `Net Profit`, `Gross Profit`, `Operating Expense`
- **Customer:** `Customer ID`, `Customer Name`, `Client`, `Buyer`
- **Geography:** `Region`, `Territory`, `Zone`, `City`, `State`
- **Extras:** `Discount`, `Payment Method`, `Customer Rating`

> If required columns are missing, Strata **never fabricates values** — it clearly reports which fields are unavailable and disables only the dependent sections.

</details>

---

## 🧪 Testing

```bash
# Strata end-to-end API, analytics, chatbot, reports & security suite
pytest business-performance-system/tests/test_system.py -v

# Legacy Streamlit prototype suite
pytest tests/test_app.py -v
```

Test coverage verifies:

- Empty-state API gating before upload
- Custom CSV schema auto-mapping (`Total Amount`, `Item Quantity`, duplicate rows, invalid dates)
- Exact Pandas KPI, profitability, and customer calculations
- Multi-turn chatbot follow-ups &amp; out-of-scope guardrails
- Valid PDF/CSV generation, path-traversal blocking &amp; non-CSV upload rejection
- Dataset replacement resetting chat history &amp; context

---

## 🛡 Security &amp; Privacy

- Strict `.csv` extension validation &amp; configurable upload size limit (`MAX_UPLOAD_MB`).
- `secure_filename()` sanitization &amp; resolved directory bounds checking to prevent path traversal.
- Zero `eval()` / `exec()` — CSV contents and user chat inputs are **never** executed as code.
- Runtime uploads &amp; generated reports are excluded from version control via `.gitignore`.
- Automatic cleanup of old uploaded files on dataset replacement or deletion.

---

## 📁 Project Structure

<details>
<summary><b>Expand directory tree</b></summary>

<br>

```text
Retail-AI-Business-Dashboard/
├── business-performance-system/   # Strata (primary Flask + Vanilla JS application)
│   ├── app.py                     # Flask entrypoint (/ landing, /app workspace)
│   ├── demo_sales_data.csv        # Sample 12-month sales CSV (235 orders)
│   ├── requirements.txt
│   ├── .env.example
│   ├── backend/
│   │   ├── routes/                # upload, dashboard, analytics, chatbot, reports
│   │   ├── services/              # csv_processor, column_mapper, analytics_engine,
│   │   │                          # insight_generator, chatbot_engine, intent_classifier,
│   │   │                          # query_processor, response_generator, business_context,
│   │   │                          # report_generator, state
│   │   └── utils/                 # validators, helpers
│   ├── frontend/
│   │   ├── landing.html           # Animated interactive landing page
│   │   ├── index.html             # Strata workspace shell
│   │   ├── assets/strata-logo.svg # Vector logo & favicon
│   │   ├── css/                   # style, dashboard, chatbot, landing, responsive
│   │   └── js/                    # app, theme, upload, dashboard, analytics, chatbot, landing
│   ├── tests/test_system.py       # End-to-end pytest suite
│   ├── uploads/                   # Runtime CSV uploads (gitignored)
│   └── generated_reports/         # Runtime PDF/CSV exports (gitignored)
├── app.py                         # Legacy Streamlit prototype
├── src/                           # Legacy Streamlit modules
├── data/retail_sales.csv          # Legacy 30-row sample CSV
├── diagrams/                      # Mermaid architecture & DFD diagrams
├── tests/test_app.py              # Legacy Streamlit tests
├── HOW_IT_WORKS.md                # Legacy Streamlit walkthrough
├── .gitignore
├── LICENSE                        # MIT License
└── README.md
```

</details>

---

<div align="center">

Built with **Python, Flask, Pandas, NumPy, Scikit-learn, Chart.js &amp; ReportLab**.  
Released under the [MIT License](LICENSE).

</div>
