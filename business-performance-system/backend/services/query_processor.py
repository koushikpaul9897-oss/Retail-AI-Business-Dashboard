import re
from difflib import get_close_matches
from typing import Any, Dict, List, Optional

import pandas as pd

from backend.services.analytics_engine import (
    compute_customer_analytics,
    compute_product_analytics,
    compute_profit_analytics,
    compute_revenue_analytics,
    compute_sales_analytics,
    compute_summary_kpis,
)
from backend.services.business_context import BusinessContext
from backend.services.insight_generator import generate_insights


def _match_products_in_query(query: str, df: pd.DataFrame) -> List[str]:
    """Identify product names explicitly or fuzzily mentioned in the query."""
    if "product_name" not in df.columns:
        return []
    products = sorted({str(p) for p in df["product_name"].dropna().unique()}, key=len, reverse=True)
    q_low = query.lower()
    matched: List[str] = []
    for p in products:
        if p.lower() in q_low and p not in matched:
            matched.append(p)
    if len(matched) < 2:
        # Check fuzzy match against tokens / phrases
        words = re.findall(r"[a-zA-Z0-9]+", q_low)
        prod_map = {p.lower(): p for p in products}
        for w in words:
            if len(w) < 4:
                continue
            close = get_close_matches(w, list(prod_map.keys()), n=1, cutoff=0.72)
            if close:
                orig = prod_map[close[0]]
                if orig not in matched:
                    matched.append(orig)
    return matched


def process_query(
    intent: str,
    query: str,
    df: pd.DataFrame,
    context: BusinessContext,
    currency: str = "₹",
) -> Dict[str, Any]:
    """Execute the verified Pandas analytics required for an intent."""
    if intent == "greeting":
        return {"intent": "greeting"}

    if intent == "out_of_scope":
        return {"intent": "out_of_scope"}

    kpis = compute_summary_kpis(df)

    if intent == "total_revenue":
        rev = compute_revenue_analytics(df)
        context.update(intent="total_revenue", metric="revenue")
        return {"intent": intent, "kpis": kpis, "revenue": rev}

    if intent == "total_profit":
        prof = compute_profit_analytics(df)
        context.update(intent="total_profit", metric="profit")
        return {"intent": intent, "kpis": kpis, "profit": prof}

    if intent == "total_orders":
        context.update(intent="total_orders", metric="orders")
        return {"intent": intent, "kpis": kpis}

    if intent in ("top_product_revenue", "top_product_sales", "top_product_profit"):
        prods = compute_product_analytics(df)
        if not prods.get("available"):
            return {"intent": intent, "available": False, "reason": prods.get("reason")}
        items = list(prods["products"])
        metric = "revenue"
        if intent == "top_product_sales":
            metric = "units" if any(i.get("units") is not None for i in items) else "orders"
            items.sort(key=lambda x: x.get(metric) or 0, reverse=True)
        elif intent == "top_product_profit":
            if not any(i.get("profit") is not None for i in items):
                return {
                    "intent": intent,
                    "available": False,
                    "reason": "Profit column is missing and cannot be derived from the available columns.",
                }
            metric = "profit"
            items.sort(key=lambda x: x.get("profit") if x.get("profit") is not None else float("-inf"), reverse=True)

        if items:
            context.update(
                intent=intent,
                metric=metric,
                entity_type="product",
                entity_name=items[0]["name"],
                ranked_entities=items,
            )
        return {"intent": intent, "available": True, "metric": metric, "items": items, "kpis": kpis}

    if intent == "underperforming_products":
        prods = compute_product_analytics(df)
        prof = compute_profit_analytics(df)
        if not prods.get("available"):
            return {"intent": intent, "available": False, "reason": prods.get("reason")}
        context.update(
            intent=intent,
            metric="revenue",
            entity_type="product",
            ranked_entities=prods.get("underperforming", []),
        )
        return {
            "intent": intent,
            "available": True,
            "underperforming": prods.get("underperforming", []),
            "loss_making": prof.get("loss_making_products", []) if prof.get("available") else [],
            "has_profit": prof.get("available", False),
        }

    if intent == "top_region":
        rev = compute_revenue_analytics(df)
        regions = rev.get("by_region", []) if rev.get("available") else []
        if regions:
            context.update(
                intent=intent,
                metric="revenue",
                entity_type="region",
                entity_name=regions[0]["name"],
                ranked_entities=regions,
            )
        return {"intent": intent, "regions": regions, "available": bool(regions)}

    if intent == "category_performance":
        rev = compute_revenue_analytics(df)
        cats = rev.get("by_category", []) if rev.get("available") else []
        if cats:
            context.update(
                intent=intent,
                metric="revenue",
                entity_type="category",
                entity_name=cats[0]["name"],
                ranked_entities=cats,
            )
        return {"intent": intent, "categories": cats, "available": bool(cats)}

    if intent in ("best_month", "monthly_trends"):
        sales = compute_sales_analytics(df)
        context.update(intent=intent, metric="revenue", entity_type="month")
        return {"intent": intent, "sales": sales}

    if intent == "customer_insights":
        cust = compute_customer_analytics(df)
        context.update(intent=intent, entity_type="customer")
        return {"intent": intent, "customers": cust}

    if intent == "compare_products":
        prods = compute_product_analytics(df)
        if not prods.get("available"):
            return {"intent": intent, "available": False, "reason": prods.get("reason")}
        items = prods["products"]
        prod_lookup = {p["name"]: p for p in items}
        mentioned = _match_products_in_query(query, df)

        first_item: Optional[Dict[str, Any]] = None
        second_item: Optional[Dict[str, Any]] = None

        if len(mentioned) >= 2:
            first_item = prod_lookup.get(mentioned[0])
            second_item = prod_lookup.get(mentioned[1])
        elif len(mentioned) == 1:
            first_item = prod_lookup.get(mentioned[0])
            if re.search(r"\b(second|2nd|runner)\b", query.lower()) and len(items) >= 2:
                second_item = items[1] if items[0]["name"] != first_item["name"] else items[0]
            elif context.last_entity_name and context.last_entity_name != first_item["name"]:
                second_item = prod_lookup.get(context.last_entity_name)
            elif len(items) >= 2:
                second_item = items[1] if items[0]["name"] != first_item["name"] else items[0]
        else:
            # Follow-up: "Compare it with the second-best product"
            ranked = context.last_ranked_entities if context.last_entity_type == "product" else items
            if len(ranked) >= 2:
                first_item = ranked[0]
                second_item = ranked[1]

        if not first_item or not second_item:
            return {
                "intent": intent,
                "available": False,
                "reason": "Need at least two valid products to compare. Specify two product names from your dataset.",
            }

        context.update(
            intent=intent,
            entity_type="product",
            entity_name=first_item["name"],
            ranked_entities=items,
        )
        return {"intent": intent, "available": True, "first": first_item, "second": second_item}

    if intent == "followup_amount":
        ranked = context.last_ranked_entities
        entity_name = context.last_entity_name
        metric = context.last_metric or "revenue"
        if "profit" in query.lower():
            metric = "profit"
        elif "revenue" in query.lower() or "sales" in query.lower():
            metric = "revenue"
        if not entity_name and ranked:
            entity_name = ranked[0]["name"]
        target = next((r for r in ranked if r.get("name") == entity_name), None)
        if not target:
            return {"intent": "total_revenue", "kpis": kpis, "revenue": compute_revenue_analytics(df)}
        return {
            "intent": "followup_amount",
            "entity_type": context.last_entity_type or "item",
            "entity": target,
            "metric": metric,
        }

    if intent == "risks":
        insights = generate_insights(df, currency)
        return {"intent": intent, "insights": insights}

    if intent == "opportunities":
        insights = generate_insights(df, currency)
        return {"intent": intent, "insights": insights}

    if intent == "full_report":
        insights = generate_insights(df, currency)
        sales = compute_sales_analytics(df)
        prods = compute_product_analytics(df)
        rev = compute_revenue_analytics(df)
        return {
            "intent": intent,
            "kpis": kpis,
            "sales": sales,
            "products": prods,
            "revenue": rev,
            "insights": insights,
        }

    return {"intent": "out_of_scope"}
