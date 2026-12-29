# How the Retail AI Business Dashboard Works

This project is a **Streamlit-based Business Performance & Decision Support Dashboard** built with Python, pandas, and scikit-learn. It loads monthly retail sales data, cleans it, calculates business KPIs, compares machine learning models to forecast next month's sales, and generates rule-based management recommendations.

The bundled dataset (`data/retail_sales.csv`) contains **30 simulated records**: 5 products across 6 months (July–December 2025) in the `East` region.

---

## Project Structure

```text
Retail-AI-Business-Dashboard/
├── app.py                  # Streamlit web UI and dashboard layout
├── requirements.txt        # Python dependencies
├── data/
│   └── retail_sales.csv    # Sample dataset (30 rows, 6 months, 5 products)
├── src/
│   ├── __init__.py
│   ├── preprocess.py       # CSV loading, validation, cleaning & feature derivation
│   ├── analysis.py         # KPI, product/region, monthly & yearly aggregations
│   ├── model.py            # Feature engineering, model evaluation & forecasting
│   └── recommend.py        # Rule-based recommendation engine
├── tests/
│   └── test_app.py         # Automated pytest suite (TC01–TC12)
└── diagrams/               # Mermaid (.mmd) architecture, DFD, ML, DSS & flow diagrams
```

---

## End-to-End Data Flow

```text
CSV file (uploaded or data/retail_sales.csv)
        │
        ▼
src/preprocess.py   ──▶ load_data() validates columns & non-empty file
        │               clean_data() deduplicates, parses types, imputes gaps,
        │               and computes Revenue, COGS, Gross_Profit, Net_Profit
        ▼
app.py sidebar      ──▶ User filters by Region
        │
        ├──▶ src/analysis.py   ──▶ Headline KPIs + Trends + Product/Region tables
        ├──▶ src/model.py      ──▶ Backtest on last 2 months + Next-month forecast
        └──▶ src/recommend.py  ──▶ Prioritized rule-based advice (High / Medium / Low)
```

---

## Module-by-Module Breakdown

### 1. Data Loading & Cleaning (`src/preprocess.py`)

**Required CSV columns (13):**
`Month`, `Region`, `Category`, `Product`, `Units_Sold`, `Unit_Price`, `Unit_Cost`, `Marketing_Spend`, `Operating_Expense`, `Customer_Rating`, `Customers_Start`, `Customers_New`, `Customers_End`

- `load_data(source)` reads the CSV with `pandas.read_csv`, checks that all 13 required columns exist, and rejects empty files.
- `clean_data(df)`:
  1. Drops exact duplicate rows.
  2. Parses `Month` as a datetime and coerces the 9 numeric columns (invalid values become `NaN`).
  3. Drops rows missing critical facts (`Month`, `Region`, `Product`, `Units_Sold`, `Unit_Price`, `Unit_Cost`) or having invalid values (`Units_Sold < 0` or `Unit_Price <= 0`).
  4. Fills remaining numeric gaps using the **median of the same `Product`** (falling back to `0`).
  5. Computes four financial columns:
     - `Revenue = Units_Sold × Unit_Price`
     - `COGS = Units_Sold × Unit_Cost`
     - `Gross_Profit = Revenue − COGS`
     - `Net_Profit = Gross_Profit − Operating_Expense − Marketing_Spend`
  6. Sorts rows by `Region`, `Product`, `Month`.

---

### 2. Business Analytics & KPIs (`src/analysis.py`)

- `kpi_summary(df)` computes the top 4 dashboard metrics (plus supporting figures):
  - **Total Revenue** (`sum(Revenue)`)
  - **Net Profit** (`sum(Net_Profit)`)
  - **Profit Margin %** (`100 × Net Profit / Total Revenue`)
  - **Retention %** (`100 × (Customers_End − Customers_New) / Customers_Start`)
  - Also returns `Units Sold`, `Operating Expense`, and `Avg Rating`.
- `group_summary(df, column)` groups by `Product`, `Region`, or `Category`, aggregating `Units`, `Revenue`, `Net_Profit`, average `Rating`, and `Margin_%`, sorted by `Revenue` descending.
- `monthly_summary(df)` sums `Units_Sold`, `Revenue`, and `Net_Profit` per month and computes month-over-month `Growth_%`.
- `yearly_summary(df)` provides the same rollup by year (available as a helper function; not currently displayed in the UI).

---

### 3. Machine Learning & Forecasting (`src/model.py`)

The model predicts **`Units_Sold`** for each `(Region, Product)` combination.

#### Features
- **Categorical** (one-hot encoded with `handle_unknown="ignore"`): `Region`, `Product`
- **Numeric** (passed through):
  - `Time_Index`: months elapsed since the earliest month in the dataset (`0, 1, 2, ...`).
  - `Marketing_Spend`: marketing spend for the month.
  - `Lag_1`: `Units_Sold` from the **previous month** for the same `(Region, Product)`.

#### Models Compared
Each model is wrapped in a scikit-learn `Pipeline` (`OneHotEncoder` + regressor):
1. **Baseline (last month)** — naive benchmark that predicts `Units_Sold = Lag_1`.
2. **Linear Regression** — `LinearRegression()`.
3. **Decision Tree** — `DecisionTreeRegressor(max_depth=6, random_state=42)`.
4. **Random Forest** — `RandomForestRegressor(n_estimators=200, min_samples_leaf=2, random_state=42)`.

#### Evaluation (`evaluate(df, test_months=2)`)
- Drops rows where `Lag_1` is missing (the first month has no lag).
- Requires at least `test_months + 3` remaining months (**6 total months** of input data for the default `test_months=2`).
- Uses a **time-based split**: trains on older months and tests on the **last 2 months**.
- Reports **MAE**, **MSE**, **RMSE**, and **R²** for all three models alongside the naive baseline.

#### Forecasting (`forecast_next_month(df, name)`)
- Creates placeholder rows for `max(Month) + 1 month`, carrying forward each product's last known `Unit_Price`, `Unit_Cost`, `Operating_Expense`, and `Marketing_Spend`.
- Computes `Time_Index` and `Lag_1` across history + placeholder rows.
- Requires at least 10 training rows and non-empty future rows.
- Fits the selected model on all available historical rows (with valid `Lag_1`), predicts next month's `Units` (clipped at `0` and rounded), and derives projected **Revenue** and **Net_Profit**.

---

### 4. Decision Support / Recommendations (`src/recommend.py`)

A transparent rule engine (`recommendations(df)`) compares the **most recent 3 months** against the **previous 3 months** for each product (requires at least 6 months of data):

| Condition | Priority | Triggered Advice |
| :--- | :--- | :--- |
| `margin < 0%` | **High** | Loss-making. Review price, cost, and expenses. |
| `0% ≤ margin < 12%` | **Medium** | Thin margin. Negotiate with suppliers or cut expenses. |
| `sales change ≤ -10%` | **High** | Sales fell significantly. Check demand before reordering. |
| `sales change ≥ +10%` | **Medium** | Sales rose significantly. Check for festive effects before adding stock. |
| `avg rating < 3.8` | **High** | Low customer rating. Study complaints and quality. |
| `retention < 85%` | **Medium** | Low customer retention. Try loyalty offers. |
| No rule triggered | **Low** | Keep monitoring. |

Results are sorted by priority: `High` → `Medium` → `Low`.

---

## Dashboard UI (`app.py`)

- **Sidebar**
  - CSV file uploader (optional; defaults to `data/retail_sales.csv`).
  - Region multiselect filter (defaults to all regions present in the data).
- **Top KPI Row**
  - Revenue (Rs), Net Profit (Rs), Profit Margin (%), Retention (%).
- **4 Tabs**
  1. **Trends** — Line charts for monthly revenue and monthly net profit.
  2. **Products and Regions** — Bar charts and summary tables grouped by `Product` and by `Region`.
  3. **Forecast** — Model selector (`Decision Tree`, `Random Forest`, `Linear Regression`), backtest error table on the last 2 months, and next-month projected revenue, net profit, and per-product breakdown.
  4. **Recommendations** — Prioritized table of actionable suggestions from `src/recommend.py`.

---

## Running the App & Tests

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run the Dashboard
```bash
streamlit run app.py
```

### Run Tests
```bash
pytest
```
The test suite (`tests/test_app.py`) covers 12 checks (`TC01`–`TC12`): CSV loading, missing columns, empty files, row count, missing value imputation, revenue/margin math, model evaluation metrics, next-month forecasting, short-history error handling, recommendation priorities, and a smoke test that runs the Streamlit app via `AppTest`.
