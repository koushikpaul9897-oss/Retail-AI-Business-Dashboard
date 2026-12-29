# Strata — Business Performance Analysis & Decision Support System

A complete, locally-run Business Intelligence web application built with **HTML5, CSS3, Vanilla JavaScript, Chart.js, Python, Flask, Pandas, NumPy, Scikit-learn, and ReportLab**.

- **Zero external AI APIs** (no OpenAI, Gemini, or Claude API calls).
- **Zero mandatory database** (MongoDB optional; all CSV analysis runs locally in Python/Pandas).
- **Strict monochromatic SaaS UI** with full Light & Dark mode (`localStorage` persisted).

## Run Locally

```bash
cd business-performance-system
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## REST API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health & engine info |
| `POST` | `/api/upload` | Upload & process CSV with auto column detection |
| `GET` | `/api/dataset` | Active dataset metadata & validation summary |
| `GET` | `/api/dataset/preview` | Preview first 20 rows |
| `POST` | `/api/dataset/mapping` | Apply manual column mapping override |
| `DELETE` | `/api/dataset` | Delete dataset & reset chat context |
| `GET` | `/api/dashboard/summary` | Headline KPIs |
| `GET` | `/api/dashboard/charts` | Chart.js payloads |
| `GET` | `/api/analytics/sales` | Daily/weekly/monthly/yearly sales, trends & forecast |
| `GET` | `/api/analytics/revenue` | Revenue breakdowns by product, category, region, customer |
| `GET` | `/api/analytics/profit` | Profitability, margins & loss-making products |
| `GET` | `/api/analytics/products` | Product rankings & underperforming detection |
| `GET` | `/api/analytics/customers` | Individual or cohort customer metrics |
| `GET` | `/api/insights` | Grounded highlights, risks, opportunities & recommendations |
| `POST` | `/api/chat` | Local conversational BI engine |
| `DELETE` | `/api/chat/history` | Clear chat history & context |
| `POST` | `/api/reports/generate` | Generate PDF or CSV report |
| `GET` | `/api/reports/download/<file>` | Download generated report (path-traversal safe) |

## Run Tests

```bash
pytest -v
```
