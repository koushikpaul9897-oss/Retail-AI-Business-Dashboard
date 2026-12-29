import re
from difflib import SequenceMatcher
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

# Canonical internal field names and their synonyms / expected types
CANONICAL_SCHEMA: Dict[str, Dict[str, Any]] = {
    "order_id": {
        "label": "Order ID",
        "kind": "id",
        "synonyms": [
            "order id", "order_id", "orderid", "invoice id", "invoice", "invoice_no",
            "invoice no", "transaction id", "txn id", "receipt id", "order number",
            "order no", "bill no", "sale id", "record id",
        ],
    },
    "order_date": {
        "label": "Order Date",
        "kind": "date",
        "synonyms": [
            "order date", "order_date", "date", "month", "sale date", "sales date",
            "transaction date", "invoice date", "purchase date", "created at", "period",
            "order month", "billing date", "timestamp",
        ],
    },
    "product_name": {
        "label": "Product Name",
        "kind": "text",
        "synonyms": [
            "product name", "product", "item name", "item", "sku name", "product title",
            "merchandise", "goods", "product_name", "sku", "product description",
        ],
    },
    "product_category": {
        "label": "Product Category",
        "kind": "text",
        "synonyms": [
            "product category", "category", "sub category", "subcategory", "department",
            "product line", "product type", "segment", "class", "group", "product_category",
        ],
    },
    "quantity": {
        "label": "Quantity",
        "kind": "numeric",
        "synonyms": [
            "quantity", "qty", "units sold", "units", "item quantity", "items sold",
            "unit count", "volume", "order qty", "sold qty", "count", "units_sold",
        ],
    },
    "unit_price": {
        "label": "Unit Price",
        "kind": "numeric",
        "synonyms": [
            "unit price", "price", "selling price", "sale price", "item price",
            "rate", "unit rate", "unit_price", "list price", "mrp", "price per unit",
        ],
    },
    "unit_cost": {
        "label": "Unit Cost",
        "kind": "numeric",
        "synonyms": [
            "unit cost", "unit_cost", "cost per unit", "purchase price", "buy price",
            "wholesale price", "item cost", "cogs per unit",
        ],
    },
    "revenue": {
        "label": "Revenue",
        "kind": "numeric",
        "synonyms": [
            "revenue", "total revenue", "total amount", "total price", "total",
            "net sales", "gross sales", "amount", "line total", "order value",
            "order total", "subtotal", "sales amount", "turnover",
        ],
    },
    "sales": {
        "label": "Sales",
        "kind": "numeric",
        "synonyms": [
            "sales", "sale amount", "gross revenue", "net revenue", "total sales",
            "sales value", "sales revenue",
        ],
    },
    "profit": {
        "label": "Profit",
        "kind": "numeric",
        "synonyms": [
            "profit", "net profit", "gross profit", "margin amount", "earnings",
            "net income", "net_profit", "gross_profit", "profit amount", "gain",
        ],
    },
    "cost": {
        "label": "Cost",
        "kind": "numeric",
        "synonyms": [
            "cost", "total cost", "cogs", "cost of goods sold", "expense",
            "expenses", "operating expense", "operating_expense", "total expense",
            "product cost", "cost amount",
        ],
    },
    "marketing_spend": {
        "label": "Marketing Spend",
        "kind": "numeric",
        "synonyms": [
            "marketing spend", "marketing_spend", "ad spend", "advertising",
            "marketing cost", "promo spend", "promotion cost",
        ],
    },
    "customer_id": {
        "label": "Customer ID",
        "kind": "id",
        "synonyms": [
            "customer id", "customer_id", "cust id", "client id", "buyer id",
            "user id", "member id", "account id", "customer code",
        ],
    },
    "customer_name": {
        "label": "Customer Name",
        "kind": "text",
        "synonyms": [
            "customer name", "customer", "client name", "client", "buyer name",
            "buyer", "account name", "customer_name", "full name",
        ],
    },
    "region": {
        "label": "Region",
        "kind": "text",
        "synonyms": [
            "region", "territory", "zone", "area", "market", "state",
            "country", "branch", "location", "store region",
        ],
    },
    "city": {
        "label": "City",
        "kind": "text",
        "synonyms": [
            "city", "town", "store city", "branch city", "municipality", "metro",
        ],
    },
    "discount": {
        "label": "Discount",
        "kind": "numeric",
        "synonyms": [
            "discount", "discount amount", "discount %", "discount pct",
            "rebate", "promo discount", "markdown",
        ],
    },
    "payment_method": {
        "label": "Payment Method",
        "kind": "text",
        "synonyms": [
            "payment method", "payment", "payment type", "pay mode", "payment mode",
            "method", "card type", "payment_method", "transaction type",
        ],
    },
    "rating": {
        "label": "Customer Rating",
        "kind": "numeric",
        "synonyms": [
            "customer rating", "customer_rating", "rating", "review score",
            "score", "stars", "satisfaction",
        ],
    },
    "customers_start": {
        "label": "Customers Start",
        "kind": "numeric",
        "synonyms": ["customers start", "customers_start", "starting customers"],
    },
    "customers_new": {
        "label": "Customers New",
        "kind": "numeric",
        "synonyms": ["customers new", "customers_new", "new customers"],
    },
    "customers_end": {
        "label": "Customers End",
        "kind": "numeric",
        "synonyms": ["customers end", "customers_end", "ending customers"],
    },
}


def _normalize(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", " ", str(name).strip().lower())
    return re.sub(r"\s+", " ", s).strip()


def _infer_series_kind(series: pd.Series) -> str:
    non_null = series.dropna()
    if non_null.empty:
        return "empty"
    if pd.api.types.is_numeric_dtype(non_null):
        return "numeric"
    if pd.api.types.is_datetime64_any_dtype(non_null):
        return "date"
    sample = non_null.astype(str).head(40)
    # Check numeric parseability
    num_parsed = pd.to_numeric(
        sample.str.replace(r"[₹$,€£,\s]", "", regex=True), errors="coerce"
    )
    if num_parsed.notna().mean() >= 0.8:
        return "numeric"
    # Check date parseability
    if sample.str.contains(r"[-/]|20\d{2}|19\d{2}|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec", case=False, regex=True).mean() >= 0.6:
        dt_parsed = pd.to_datetime(sample, errors="coerce", format="mixed")
        if dt_parsed.notna().mean() >= 0.8:
            return "date"
    return "text"


def _score_pair(col_name: str, series_kind: str, field: str, meta: Dict[str, Any]) -> float:
    norm_col = _normalize(col_name)
    synonyms = [_normalize(s) for s in meta["synonyms"]]
    best = 0.0
    for syn in synonyms:
        if norm_col == syn:
            best = max(best, 1.0)
        elif syn in norm_col or norm_col in syn:
            ratio = min(len(norm_col), len(syn)) / max(len(norm_col), len(syn), 1)
            best = max(best, 0.72 + 0.18 * ratio)
        else:
            sim = SequenceMatcher(None, norm_col, syn).ratio()
            best = max(best, sim * 0.88)

    expected = meta["kind"]
    # Type compatibility adjustment
    if expected == "numeric":
        if series_kind == "numeric":
            best = min(1.0, best + 0.06)
        elif series_kind == "date":
            best *= 0.2
        elif series_kind == "text":
            best *= 0.35
    elif expected == "date":
        if series_kind == "date":
            best = min(1.0, best + 0.12)
        elif series_kind == "numeric":
            best *= 0.25
        elif series_kind == "text":
            best *= 0.45
    elif expected == "text":
        if series_kind == "numeric" or series_kind == "date":
            best *= 0.3
    elif expected == "id":
        # IDs can be numeric or alphanumeric
        if series_kind == "date":
            best *= 0.2
    return round(best, 3)


def detect_column_mapping(
    df: pd.DataFrame,
    threshold: float = 0.58,
) -> Tuple[Dict[str, Optional[str]], Dict[str, float], List[Dict[str, Any]]]:
    """Automatically map CSV columns to canonical internal fields.

    Returns:
      - mapping: {canonical_field: csv_column_or_None}
      - confidence: {canonical_field: float}
      - candidates: list of per-column metadata for the UI mapper
    """
    col_kinds = {col: _infer_series_kind(df[col]) for col in df.columns}
    pairs: List[Tuple[float, str, str]] = []
    for field, meta in CANONICAL_SCHEMA.items():
        for col in df.columns:
            score = _score_pair(col, col_kinds[col], field, meta)
            if score >= threshold:
                pairs.append((score, field, col))

    # Greedy highest-score assignment so each CSV column is mapped at most once
    pairs.sort(key=lambda x: x[0], reverse=True)
    mapping: Dict[str, Optional[str]] = {field: None for field in CANONICAL_SCHEMA}
    confidence: Dict[str, float] = {field: 0.0 for field in CANONICAL_SCHEMA}
    used_cols = set()

    for score, field, col in pairs:
        if mapping[field] is None and col not in used_cols:
            mapping[field] = col
            confidence[field] = score
            used_cols.add(col)

    candidates = []
    for col in df.columns:
        assigned = next((f for f, c in mapping.items() if c == col), None)
        samples = df[col].dropna().astype(str).head(3).tolist()
        candidates.append({
            "column": col,
            "inferred_type": col_kinds[col],
            "mapped_to": assigned,
            "confidence": confidence[assigned] if assigned else 0.0,
            "sample_values": samples,
        })

    return mapping, confidence, candidates


def get_schema_options() -> List[Dict[str, str]]:
    return [
        {"field": field, "label": meta["label"], "kind": meta["kind"]}
        for field, meta in CANONICAL_SCHEMA.items()
    ]
