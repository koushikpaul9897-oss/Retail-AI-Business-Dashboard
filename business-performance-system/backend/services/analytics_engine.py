from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from backend.utils.helpers import safe_float, safe_round, sanitize_for_json


def _has(df: pd.DataFrame, col: str) -> bool:
    return col in df.columns and df[col].notna().any()


def _order_count(df: pd.DataFrame) -> int:
    if _has(df, "order_id"):
        return int(df["order_id"].dropna().nunique())
    return int(len(df))


def _compute_pct_growth(series: pd.Series) -> List[Optional[float]]:
    if series.empty:
        return []
    pct = series.pct_change() * 100.0
    return [safe_round(v, 2) if pd.notna(v) and np.isfinite(v) else None for v in pct]


def compute_summary_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Headline KPIs computed strictly from available columns."""
    total_orders = _order_count(df)
    has_rev = _has(df, "revenue")
    has_profit = _has(df, "profit")
    has_qty = _has(df, "quantity")

    total_revenue = safe_float(df["revenue"].sum()) if has_rev else None
    total_profit = safe_float(df["profit"].sum()) if has_profit else None
    total_units = safe_float(df["quantity"].sum()) if has_qty else None

    aov = (
        safe_round(total_revenue / total_orders, 2)
        if (has_rev and total_orders > 0 and total_revenue is not None)
        else None
    )
    profit_margin = (
        safe_round((total_profit / total_revenue) * 100.0, 2)
        if (has_rev and has_profit and total_revenue and total_revenue != 0)
        else None
    )
    avg_revenue = safe_round(df["revenue"].mean(), 2) if has_rev else None
    avg_profit = safe_round(df["profit"].mean(), 2) if has_profit else None

    unique_customers = None
    if _has(df, "customer_id"):
        unique_customers = int(df["customer_id"].dropna().nunique())
    elif _has(df, "customer_name"):
        unique_customers = int(df["customer_name"].dropna().nunique())

    date_range = None
    if _has(df, "order_date"):
        dmin = df["order_date"].min()
        dmax = df["order_date"].max()
        if pd.notna(dmin) and pd.notna(dmax):
            date_range = {"start": dmin.strftime("%Y-%m-%d"), "end": dmax.strftime("%Y-%m-%d")}

    retention_pct = None
    if _has(df, "customers_start") and _has(df, "customers_end") and _has(df, "customers_new"):
        start = safe_float(df["customers_start"].sum())
        retained = safe_float(df["customers_end"].sum()) - safe_float(df["customers_new"].sum())
        if start > 0:
            retention_pct = safe_round(100.0 * retained / start, 2)

    avg_rating = safe_round(df["rating"].mean(), 2) if _has(df, "rating") else None

    return sanitize_for_json({
        "available": {
            "revenue": has_rev,
            "profit": has_profit,
            "quantity": has_qty,
            "date": _has(df, "order_date"),
            "product": _has(df, "product_name"),
            "category": _has(df, "product_category"),
            "region": _has(df, "region"),
            "customer": unique_customers is not None,
        },
        "total_revenue": safe_round(total_revenue, 2) if total_revenue is not None else None,
        "average_revenue": avg_revenue,
        "total_profit": safe_round(total_profit, 2) if total_profit is not None else None,
        "average_profit": avg_profit,
        "total_orders": total_orders,
        "units_sold": safe_round(total_units, 0) if total_units is not None else None,
        "average_order_value": aov,
        "profit_margin_pct": profit_margin,
        "unique_customers": unique_customers,
        "retention_pct": retention_pct,
        "avg_rating": avg_rating,
        "date_range": date_range,
    })


def _time_bucket(df: pd.DataFrame, freq: str, label_fmt: str) -> List[Dict[str, Any]]:
    if not _has(df, "order_date") or not _has(df, "revenue"):
        return []
    tmp = df.dropna(subset=["order_date"]).copy()
    if tmp.empty:
        return []
    tmp["period"] = tmp["order_date"].dt.to_period(freq)
    agg_dict: Dict[str, Any] = {"revenue": ("revenue", "sum")}
    if _has(tmp, "profit"):
        agg_dict["profit"] = ("profit", "sum")
    if _has(tmp, "quantity"):
        agg_dict["units"] = ("quantity", "sum")
    if _has(tmp, "order_id"):
        agg_dict["orders"] = ("order_id", "nunique")
    else:
        agg_dict["orders"] = ("revenue", "count")

    grouped = tmp.groupby("period").agg(**agg_dict).sort_index()
    growth = _compute_pct_growth(grouped["revenue"])
    rows = []
    for idx, (period, row) in enumerate(grouped.iterrows()):
        ts = period.to_timestamp()
        item: Dict[str, Any] = {
            "period": ts.strftime(label_fmt),
            "revenue": safe_round(row["revenue"], 2),
            "orders": int(row["orders"]),
            "growth_pct": growth[idx],
        }
        if "profit" in grouped.columns:
            item["profit"] = safe_round(row["profit"], 2)
        if "units" in grouped.columns:
            item["units"] = safe_round(row["units"], 0)
        rows.append(item)
    return rows


def compute_sales_analytics(df: pd.DataFrame) -> Dict[str, Any]:
    kpis = compute_summary_kpis(df)
    daily = _time_bucket(df, "D", "%Y-%m-%d")
    weekly = _time_bucket(df, "W", "%Y-%m-%d")
    monthly = _time_bucket(df, "M", "%Y-%m")
    yearly = _time_bucket(df, "Y", "%Y")

    # Trim daily if very large so chart stays crisp
    daily_display = daily[-90:] if len(daily) > 90 else daily

    trend = _analyze_trends(monthly)
    forecast = compute_forecast(df)

    return sanitize_for_json({
        "kpis": kpis,
        "daily": daily_display,
        "weekly": weekly,
        "monthly": monthly,
        "yearly": yearly,
        "trends": trend,
        "forecast": forecast,
        "missing_fields": [
            f for f, ok in [("order_date", _has(df, "order_date")), ("revenue", _has(df, "revenue"))]
            if not ok
        ],
    })


def _analyze_trends(monthly: List[Dict[str, Any]]) -> Dict[str, Any]:
    if len(monthly) < 2:
        return {
            "available": False,
            "reason": "At least 2 distinct months of data are required for trend analysis.",
        }
    revs = [safe_float(m.get("revenue")) for m in monthly]
    labels = [m["period"] for m in monthly]
    first_val, last_val = revs[0], revs[-1]
    overall_change_pct = safe_round(((last_val - first_val) / first_val) * 100.0, 2) if first_val else None

    increasing_months = []
    decreasing_months = []
    for m in monthly:
        g = m.get("growth_pct")
        if g is not None:
            if g > 0:
                increasing_months.append({"period": m["period"], "growth_pct": g})
            elif g < 0:
                decreasing_months.append({"period": m["period"], "growth_pct": g})

    best_idx = int(np.argmax(revs))
    worst_idx = int(np.argmin(revs))

    mean_rev = float(np.mean(revs))
    std_rev = float(np.std(revs))
    volatility_pct = safe_round((std_rev / mean_rev) * 100.0, 2) if mean_rev > 0 else 0.0

    # Unusual performance changes (z-score > 1.5 when >= 4 months)
    anomalies = []
    if len(revs) >= 4 and std_rev > 0:
        for label, val in zip(labels, revs):
            z = (val - mean_rev) / std_rev
            if abs(z) >= 1.5:
                anomalies.append({
                    "period": label,
                    "revenue": safe_round(val, 2),
                    "z_score": safe_round(z, 2),
                    "direction": "spike" if z > 0 else "drop",
                })

    # Simple linear slope for direction
    x = np.arange(len(revs), dtype=float)
    slope = float(np.polyfit(x, revs, 1)[0]) if len(revs) >= 2 else 0.0
    if overall_change_pct is not None and abs(overall_change_pct) < 3.0:
        direction = "stable"
    elif slope > 0:
        direction = "increasing"
    elif slope < 0:
        direction = "decreasing"
    else:
        direction = "stable"

    return {
        "available": True,
        "direction": direction,
        "overall_change_pct": overall_change_pct,
        "best_month": {"period": labels[best_idx], "revenue": safe_round(revs[best_idx], 2)},
        "worst_month": {"period": labels[worst_idx], "revenue": safe_round(revs[worst_idx], 2)},
        "volatility_pct": volatility_pct,
        "increasing_months": increasing_months,
        "decreasing_months": decreasing_months,
        "anomalies": anomalies,
    }


def _group_metric(df: pd.DataFrame, group_col: str) -> List[Dict[str, Any]]:
    if not _has(df, group_col):
        return []
    tmp = df.dropna(subset=[group_col]).copy()
    if tmp.empty:
        return []

    agg: Dict[str, Any] = {}
    if _has(tmp, "revenue"):
        agg["revenue"] = ("revenue", "sum")
    if _has(tmp, "profit"):
        agg["profit"] = ("profit", "sum")
    if _has(tmp, "quantity"):
        agg["units"] = ("quantity", "sum")
    if _has(tmp, "order_id"):
        agg["orders"] = ("order_id", "nunique")
    else:
        agg["orders"] = (group_col, "count")
    if _has(tmp, "rating"):
        agg["rating"] = ("rating", "mean")

    grouped = tmp.groupby(group_col).agg(**agg)
    total_rev = safe_float(grouped["revenue"].sum()) if "revenue" in grouped.columns else 0.0
    total_units = safe_float(grouped["units"].sum()) if "units" in grouped.columns else 0.0

    sort_col = "revenue" if "revenue" in grouped.columns else ("units" if "units" in grouped.columns else "orders")
    grouped = grouped.sort_values(sort_col, ascending=False)

    rows = []
    for name, row in grouped.iterrows():
        rev = safe_float(row["revenue"]) if "revenue" in grouped.columns else None
        prof = safe_float(row["profit"]) if "profit" in grouped.columns else None
        units = safe_float(row["units"]) if "units" in grouped.columns else None
        item: Dict[str, Any] = {
            "name": str(name),
            "orders": int(row["orders"]),
        }
        if rev is not None:
            item["revenue"] = safe_round(rev, 2)
            item["revenue_share_pct"] = safe_round((rev / total_rev) * 100.0, 2) if total_rev > 0 else 0.0
        if prof is not None:
            item["profit"] = safe_round(prof, 2)
            item["margin_pct"] = safe_round((prof / rev) * 100.0, 2) if (rev and rev != 0) else None
        if units is not None:
            item["units"] = safe_round(units, 0)
            item["units_share_pct"] = safe_round((units / total_units) * 100.0, 2) if total_units > 0 else 0.0
        if "rating" in grouped.columns:
            item["avg_rating"] = safe_round(row["rating"], 2)
        rows.append(item)
    return rows


def compute_revenue_analytics(df: pd.DataFrame) -> Dict[str, Any]:
    if not _has(df, "revenue"):
        return {
            "available": False,
            "reason": "No revenue or sales column is available in this dataset.",
        }
    total_rev = safe_float(df["revenue"].sum())
    avg_rev = safe_float(df["revenue"].mean())
    monthly = _time_bucket(df, "M", "%Y-%m")
    by_product = _group_metric(df, "product_name")
    by_category = _group_metric(df, "product_category")
    by_region = _group_metric(df, "region")

    cust_col = "customer_name" if _has(df, "customer_name") else ("customer_id" if _has(df, "customer_id") else None)
    by_customer = _group_metric(df, cust_col)[:15] if cust_col else []

    return sanitize_for_json({
        "available": True,
        "total_revenue": safe_round(total_rev, 2),
        "average_revenue": safe_round(avg_rev, 2),
        "monthly": monthly,
        "by_product": by_product,
        "by_category": by_category,
        "by_region": by_region,
        "by_customer": by_customer,
    })


def compute_profit_analytics(df: pd.DataFrame) -> Dict[str, Any]:
    if not _has(df, "profit"):
        return {
            "available": False,
            "reason": "No profit column was detected, and insufficient cost columns exist to calculate profit.",
        }
    total_profit = safe_float(df["profit"].sum())
    avg_profit = safe_float(df["profit"].mean())
    total_rev = safe_float(df["revenue"].sum()) if _has(df, "revenue") else None
    margin = safe_round((total_profit / total_rev) * 100.0, 2) if (total_rev and total_rev != 0) else None

    by_product = _group_metric(df, "product_name")
    by_category = _group_metric(df, "product_category")
    by_region = _group_metric(df, "region")
    monthly = _time_bucket(df, "M", "%Y-%m")

    sorted_by_profit = sorted(
        [p for p in by_product if p.get("profit") is not None],
        key=lambda x: x["profit"],
        reverse=True,
    )
    highest_profit = sorted_by_profit[:5]
    lowest_profit = list(reversed(sorted_by_profit[-5:])) if sorted_by_profit else []
    loss_making = [p for p in sorted_by_profit if p["profit"] < 0]

    return sanitize_for_json({
        "available": True,
        "total_profit": safe_round(total_profit, 2),
        "average_profit": safe_round(avg_profit, 2),
        "total_revenue": safe_round(total_rev, 2) if total_rev is not None else None,
        "profit_margin_pct": margin,
        "by_product": sorted_by_profit,
        "by_category": by_category,
        "by_region": by_region,
        "monthly": monthly,
        "highest_profit_products": highest_profit,
        "lowest_profit_products": lowest_profit,
        "loss_making_products": loss_making,
    })


def compute_product_analytics(df: pd.DataFrame) -> Dict[str, Any]:
    if not _has(df, "product_name"):
        return {
            "available": False,
            "reason": "No product column was detected in this dataset.",
        }
    products = _group_metric(df, "product_name")
    categories = _group_metric(df, "product_category")

    for rank, item in enumerate(products, start=1):
        item["rank"] = rank

    best_selling = (
        sorted(products, key=lambda x: x.get("units", x.get("orders", 0)), reverse=True)[:5]
        if products
        else []
    )
    # Underperforming: bottom 25% (at least 1 if > 1 product) or negative profit
    cutoff_idx = max(1, len(products) - max(1, len(products) // 4)) if len(products) > 1 else len(products)
    underperforming = products[cutoff_idx:] if len(products) > 1 else []
    loss_ids = {p["name"] for p in underperforming}
    for p in products:
        if p.get("profit") is not None and p["profit"] < 0 and p["name"] not in loss_ids:
            underperforming.append(p)

    return sanitize_for_json({
        "available": True,
        "total_products": len(products),
        "products": products,
        "top_10": products[:10],
        "best_selling": best_selling,
        "underperforming": underperforming,
        "categories": categories,
    })


def compute_customer_analytics(df: pd.DataFrame) -> Dict[str, Any]:
    cust_key = "customer_id" if _has(df, "customer_id") else ("customer_name" if _has(df, "customer_name") else None)
    if not cust_key:
        # Check aggregate cohort fields
        if _has(df, "customers_start") and _has(df, "customers_end"):
            start = safe_float(df["customers_start"].sum())
            new = safe_float(df["customers_new"].sum()) if _has(df, "customers_new") else 0.0
            end = safe_float(df["customers_end"].sum())
            retained = end - new
            retention_pct = safe_round((retained / start) * 100.0, 2) if start > 0 else None
            return sanitize_for_json({
                "available": True,
                "mode": "aggregate",
                "note": "Individual customer IDs/names are not present; showing aggregate customer metrics from cohort columns.",
                "customers_start": int(start),
                "customers_new": int(new),
                "customers_end": int(end),
                "retention_pct": retention_pct,
                "avg_rating": safe_round(df["rating"].mean(), 2) if _has(df, "rating") else None,
            })
        return {
            "available": False,
            "reason": "No customer ID, customer name, or customer count columns were detected in this dataset.",
        }

    tmp = df.dropna(subset=[cust_key]).copy()
    agg: Dict[str, Any] = {}
    if _has(tmp, "order_id"):
        agg["orders"] = ("order_id", "nunique")
    else:
        agg["orders"] = (cust_key, "count")
    if _has(tmp, "revenue"):
        agg["total_spend"] = ("revenue", "sum")
    if _has(tmp, "profit"):
        agg["profit"] = ("profit", "sum")
    if _has(tmp, "quantity"):
        agg["units"] = ("quantity", "sum")
    if cust_key == "customer_id" and _has(tmp, "customer_name"):
        agg["customer_name"] = ("customer_name", "first")

    grouped = tmp.groupby(cust_key).agg(**agg).reset_index()
    unique_count = int(len(grouped))
    repeat_count = int((grouped["orders"] > 1).sum())
    repeat_rate = safe_round((repeat_count / unique_count) * 100.0, 2) if unique_count > 0 else 0.0
    avg_freq = safe_round(grouped["orders"].mean(), 2) if unique_count > 0 else 0.0

    total_spend_all = safe_float(grouped["total_spend"].sum()) if "total_spend" in grouped.columns else 0.0
    avg_spend = safe_round(grouped["total_spend"].mean(), 2) if "total_spend" in grouped.columns else None

    if "total_spend" in grouped.columns:
        grouped = grouped.sort_values("total_spend", ascending=False)
    else:
        grouped = grouped.sort_values("orders", ascending=False)

    # Simple spend/frequency segmentation
    segments = []
    if "total_spend" in grouped.columns and unique_count >= 3:
        q75 = grouped["total_spend"].quantile(0.75)
        q25 = grouped["total_spend"].quantile(0.25)
        high_val = int((grouped["total_spend"] >= q75).sum())
        mid_val = int(((grouped["total_spend"] < q75) & (grouped["total_spend"] > q25)).sum())
        low_val = int((grouped["total_spend"] <= q25).sum())
        segments = [
            {"segment": "High Value (Top 25%)", "customers": high_val},
            {"segment": "Mid Value (Middle 50%)", "customers": mid_val},
            {"segment": "Low Value (Bottom 25%)", "customers": low_val},
        ]

    top_customers = []
    for _, row in grouped.head(10).iterrows():
        label = str(row["customer_name"]) if "customer_name" in grouped.columns and pd.notna(row["customer_name"]) else str(row[cust_key])
        spend = safe_float(row["total_spend"]) if "total_spend" in grouped.columns else None
        top_customers.append({
            "customer": label,
            "orders": int(row["orders"]),
            "total_spend": safe_round(spend, 2) if spend is not None else None,
            "contribution_pct": safe_round((spend / total_spend_all) * 100.0, 2) if (spend is not None and total_spend_all > 0) else None,
        })

    return sanitize_for_json({
        "available": True,
        "mode": "individual",
        "unique_customers": unique_count,
        "repeat_customers": repeat_count,
        "repeat_rate_pct": repeat_rate,
        "avg_purchase_frequency": avg_freq,
        "avg_customer_spend": avg_spend,
        "top_customers": top_customers,
        "segments": segments,
    })


def compute_forecast(df: pd.DataFrame, periods_ahead: int = 3) -> Dict[str, Any]:
    """Basic statistical linear-regression forecast when >= 4 months of data exist."""
    monthly = _time_bucket(df, "M", "%Y-%m")
    if len(monthly) < 4:
        return {
            "available": False,
            "reason": f"At least 4 months of historical data are required to generate a statistical forecast (currently {len(monthly)} month(s)).",
        }
    y = np.array([safe_float(m["revenue"]) for m in monthly], dtype=float)
    X = np.arange(len(y), dtype=float).reshape(-1, 1)
    model = LinearRegression().fit(X, y)
    r2 = safe_round(model.score(X, y), 3)

    last_period = pd.Period(monthly[-1]["period"], freq="M")
    forecast_rows = []
    for step in range(1, periods_ahead + 1):
        pred = max(0.0, float(model.predict([[len(y) - 1 + step]])[0]))
        future_p = last_period + step
        forecast_rows.append({
            "period": future_p.strftime("%Y-%m"),
            "predicted_revenue": safe_round(pred, 2),
            "is_forecast": True,
        })

    return sanitize_for_json({
        "available": True,
        "method": "Ordinary Least Squares Linear Trend",
        "historical_months": len(monthly),
        "r2_score": r2,
        "slope_per_month": safe_round(float(model.coef_[0]), 2),
        "predictions": forecast_rows,
        "disclaimer": "Statistical projection based solely on historical monthly totals. Actual future results may vary.",
    })


def compute_dashboard_charts(df: pd.DataFrame) -> Dict[str, Any]:
    """Consolidated chart payloads for the Overview Dashboard."""
    monthly = _time_bucket(df, "M", "%Y-%m")
    by_category = _group_metric(df, "product_category")
    by_product = _group_metric(df, "product_name")[:10]
    by_region = _group_metric(df, "region")
    forecast = compute_forecast(df)

    return sanitize_for_json({
        "revenue_over_time": monthly,
        "monthly_sales": monthly,
        "sales_by_category": by_category,
        "top_products": by_product,
        "profit_vs_revenue": by_product,
        "regional_distribution": by_region,
        "forecast": forecast,
    })
