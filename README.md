<p align="center">
  <img src="business-performance-system/frontend/assets/strata-logo.svg" width="72" height="72" alt="Strata logo">
</p>

<h1 align="center">Strata — Business Performance &amp; Decision Support System</h1>

<p align="center">
  A complete, local Business Intelligence platform powered by <strong>Python, Flask, Pandas, NumPy, Scikit-learn, and Chart.js</strong>.<br>
  <strong>Zero external AI APIs.</strong> <strong>Zero mandatory database.</strong> <strong>100% local CSV processing.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-4F46E5?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Flask-3.x-0EA5E9?style=flat-square&logo=flask&logoColor=white" alt="Flask">
  <img src="https://img.shields.io/badge/Analytics-Pandas%20%2B%20NumPy-10B981?style=flat-square" alt="Pandas + NumPy">
  <img src="https://img.shields.io/badge/License-MIT-slate?style=flat-square" alt="MIT License">
</p>

---

## Features

- **Animated Interactive Landing Page (`/`)** — Slate + Indigo SaaS design with Light & Dark mode, interactive Overview / Forecast / Assistant preview tabs, scroll reveals, and subtle hover spotlight effects.
- **Progressive Workspace (`/app`)** — Until a CSV is uploaded, only **Overview**, **Upload Dataset**, **Dark Mode**, and **Settings** are shown. All Analytics & Intelligence sections unlock automatically once data is loaded.
- **Intelligent CSV Upload & Column Mapping** — Drag-and-drop upload, validation report (empty rows, duplicates, missing values, invalid dates/numbers), 20-row preview, synonym/fuzzy/type-based auto-mapping (e.g. `Total Amount` → `revenue`, `Item Quantity` → `quantity`), and manual mapping override.
- **Full Python/Pandas Analytics Engine**
  - **Sales Analytics** — Daily, weekly, monthly, and yearly aggregations, anomaly detection, and linear-regression forecasting (when ≥ 4 months exist).
  - **Revenue Analysis** — Breakdowns by product, category, region, and customer with share percentages.
  - **Profitability Analysis** — Profit totals, margins, highest/lowest-profit products, and loss-making product detection.
  - **Product Performance** — Rankings, contribution shares, and underperforming alerts.
  - **Customer Insights** — Unique/repeat buyers, purchase frequency, average spend, top customers, and quartile segments (or aggregate cohort metrics when IDs aren't present).
- **Grounded Business Insights** — Automatically surfaces key highlights, risks, growth opportunities, and prioritized strategic recommendations derived strictly from calculated Pandas values.
- **Local AI Business Assistant** — Custom TF-IDF + regex + fuzzy-matching conversational engine (zero external API calls) supporting natural-language queries, multi-turn follow-ups (*"How much?"*, *"Compare it with the second-best product"*), Markdown tables, out-of-scope guardrails, and automatic context reset when datasets change.
- **PDF & CSV Exports** — Generate monochromatic ReportLab PDF executive reports and CSV analytical summaries with path-traversal protection.

---

## Quick Start (Strata Web App)

```bash
cd business-performance-system
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://127.0.0.1:5000** in your browser and click **Get Started**.

### Try the Bundled Demo Dataset
Upload `business-performance-system/demo_sales_data.csv` (235 orders, 12 months, 16 auto-mapped columns, 10 products including a deliberately loss-making product to trigger risk insights).

---

## Running Tests

```bash
# Strata (Flask REST API, analytics, chatbot, reports, security)
pytest business-performance-system/tests/test_system.py -v

# Legacy Streamlit prototype
pytest tests/test_app.py -v
```

---

## Project Structure

```text
Retail-AI-Business-Dashboard/
├── business-performance-system/   # Strata (main Flask + Vanilla JS app)
│   ├── app.py                     # Flask entrypoint (/ landing, /app workspace)
│   ├── demo_sales_data.csv        # Sample 12-month sales CSV (235 rows)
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
│   │   ├── landing.html           # Interactive animated landing page
│   │   ├── index.html             # Strata workspace shell
│   │   ├── assets/strata-logo.svg # Vector logo & favicon
│   │   ├── css/                   # style, dashboard, chatbot, landing, responsive
│   │   └── js/                    # app, theme, upload, dashboard, analytics, chatbot, landing
│   ├── tests/test_system.py       # End-to-end API & engine tests
│   ├── uploads/                   # Runtime CSV uploads (gitignored)
│   └── generated_reports/         # Runtime PDF/CSV exports (gitignored)
├── app.py                         # Legacy Streamlit student demo
├── src/                           # Legacy Streamlit modules
├── data/retail_sales.csv          # Legacy 30-row sample CSV
├── diagrams/                      # Mermaid architecture & DFD diagrams
├── tests/test_app.py              # Legacy Streamlit tests
├── HOW_IT_WORKS.md                # Legacy Streamlit walkthrough
├── .gitignore
├── LICENSE                        # MIT License
└── README.md
```

---

## License

Licensed under the [MIT License](LICENSE).
