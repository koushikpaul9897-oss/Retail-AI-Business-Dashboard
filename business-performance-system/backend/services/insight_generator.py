from typing import Any, Dict, List

import pandas as pd

from backend.services.analytics_engine import (
    compute_customer_analytics,
    compute_product_analytics,
    compute_profit_analytics,
    compute_revenue_analytics,
    compute_sales_analytics,
    compute_summary_kpis,
)
from backend.utils.helpers import fmt_currency, fmt_pct, sanitize_for_json


def generate_insights(df: pd.DataFrame, currency: str = "₹") -> Dict[str, Any]:
    """Generate grounded, auditable business insights, risks, and opportunities.

    Every observation references actual calculated figures from Pandas.
    Never invents causes or fabricated statistics.
    """
    kpis = compute_summary_kpis(df)
    sales = compute_sales_analytics(df)
    revenue = compute_revenue_analytics(df)
    profit = compute_profit_analytics(df)
    products = compute_product_analytics(df)
    customers = compute_customer_analytics(df)

    highlights: List[Dict[str, str]] = []
    risks: List[Dict[str, str]] = []
    opportunities: List[Dict[str, str]] = []
    recommendations: List[Dict[str, str]] = []

    # 1. Revenue & profit headline
    if kpis.get("total_revenue") is not None:
        msg = f"Total recorded revenue is {fmt_currency(kpis['total_revenue'], currency)} across {kpis['total_orders']:,} orders"
        if kpis.get("average_order_value") is not None:
            msg += f" (average order value: {fmt_currency(kpis['average_order_value'], currency)})"
        highlights.append({
            "category": "Revenue",
            "title": "Overall Revenue Performance",
            "detail": msg + ".",
        })

    if kpis.get("total_profit") is not None and kpis.get("profit_margin_pct") is not None:
        margin = kpis["profit_margin_pct"]
        highlights.append({
            "category": "Profitability",
            "title": "Overall Profit Margin",
            "detail": f"Total profit is {fmt_currency(kpis['total_profit'], currency)}, representing a {fmt_pct(margin)} profit margin.",
        })
        if margin < 0:
            risks.append({
                "severity": "High",
                "title": "Negative Overall Profit Margin",
                "detail": f"Overall profit margin is {fmt_pct(margin)}, indicating total costs exceed total revenue.",
            })
            recommendations.append({
                "priority": "High",
                "title": "Urgent Cost & Pricing Review",
                "detail": "Audit cost structures and unit pricing on loss-making products to restore positive gross margins.",
            })
        elif margin < 12:
            risks.append({
                "severity": "Medium",
                "title": "Thin Overall Profit Margin",
                "detail": f"Overall profit margin is {fmt_pct(margin)}, leaving limited buffer for expense fluctuations.",
            })
            recommendations.append({
                "priority": "Medium",
                "title": "Margin Improvement Initiative",
                "detail": "Negotiate supplier costs, reduce unnecessary expenses, or evaluate selective price optimization.",
            })

    # 2. Product highlights, concentration & risks
    if products.get("available") and products.get("products"):
        prods = products["products"]
        top = prods[0]
        if top.get("revenue") is not None:
            highlights.append({
                "category": "Product",
                "title": "Top Revenue Product",
                "detail": f"{top['name']} leads revenue with {fmt_currency(top['revenue'], currency)} ({fmt_pct(top.get('revenue_share_pct', 0))} of total revenue).",
            })
            # Concentration risk
            if top.get("revenue_share_pct", 0) >= 40 and len(prods) >= 3:
                risks.append({
                    "severity": "Medium",
                    "title": "High Revenue Concentration",
                    "detail": f"{top['name']} alone accounts for {fmt_pct(top['revenue_share_pct'])} of total revenue, increasing dependency on a single product.",
                })
                recommendations.append({
                    "priority": "Medium",
                    "title": "Diversify Product Revenue",
                    "detail": f"Promote complementary products alongside {top['name']} to reduce single-product revenue exposure.",
                })

        # High sales but low margin
        high_rev_low_margin = [
            p for p in prods
            if p.get("revenue_share_pct", 0) >= 15
            and p.get("margin_pct") is not None
            and p["margin_pct"] < 15
        ]
        for p in high_rev_low_margin[:3]:
            risks.append({
                "severity": "Medium",
                "title": f"High-Revenue, Low-Margin Product: {p['name']}",
                "detail": f"{p['name']} contributes {fmt_pct(p['revenue_share_pct'])} of revenue but achieves only a {fmt_pct(p['margin_pct'])} margin.",
            })
            recommendations.append({
                "priority": "High",
                "title": f"Optimize Margin on {p['name']}",
                "detail": f"Because {p['name']} drives substantial sales volume, even a small improvement in pricing or unit cost can meaningfully lift total profit.",
            })

        # High-margin opportunity products
        if len(prods) >= 2:
            med_share = 100.0 / len(prods)
            high_margin_low_share = [
                p for p in prods
                if p.get("margin_pct") is not None
                and p["margin_pct"] >= 20
                and p.get("revenue_share_pct", 0) < med_share
            ]
            for p in high_margin_low_share[:2]:
                opportunities.append({
                    "title": f"Scale High-Margin Product: {p['name']}",
                    "detail": f"{p['name']} achieves a {fmt_pct(p['margin_pct'])} margin but represents only {fmt_pct(p.get('revenue_share_pct', 0))} of revenue.",
                })
                recommendations.append({
                    "priority": "Medium",
                    "title": f"Expand Visibility for {p['name']}",
                    "detail": f"Test targeted promotion or bundling for {p['name']} given its strong observed profit margin.",
                })

    # 3. Loss-making products
    if profit.get("available") and profit.get("loss_making_products"):
        for p in profit["loss_making_products"][:3]:
            risks.append({
                "severity": "High",
                "title": f"Loss-Making Product: {p['name']}",
                "detail": f"{p['name']} recorded a net loss of {fmt_currency(p['profit'], currency)} ({fmt_pct(p.get('margin_pct', 0))} margin).",
            })

    # 4. Category & region
    if revenue.get("available") and revenue.get("by_category"):
        cats = revenue["by_category"]
        top_cat = cats[0]
        highlights.append({
            "category": "Category",
            "title": "Leading Category",
            "detail": f"{top_cat['name']} generates {fmt_currency(top_cat['revenue'], currency)} ({fmt_pct(top_cat.get('revenue_share_pct', 0))} of revenue).",
        })
        if profit.get("available") and profit.get("by_category"):
            prof_cats = sorted(
                [c for c in profit["by_category"] if c.get("profit") is not None],
                key=lambda x: x["profit"],
                reverse=True,
            )
            if prof_cats:
                best_pc = prof_cats[0]
                highlights.append({
                    "category": "Category",
                    "title": "Most Profitable Category",
                    "detail": f"{best_pc['name']} produced {fmt_currency(best_pc['profit'], currency)} in profit ({fmt_pct(best_pc.get('margin_pct', 0))} margin).",
                })

    if revenue.get("available") and revenue.get("by_region"):
        regs = revenue["by_region"]
        if len(regs) >= 2:
            best_reg, worst_reg = regs[0], regs[-1]
            highlights.append({
                "category": "Region",
                "title": "Top Performing Region",
                "detail": f"{best_reg['name']} leads with {fmt_currency(best_reg['revenue'], currency)} ({fmt_pct(best_reg.get('revenue_share_pct', 0))} share).",
            })
            opportunities.append({
                "title": f"Growth Headroom in {worst_reg['name']}",
                "detail": f"{worst_reg['name']} currently accounts for {fmt_currency(worst_reg['revenue'], currency)} ({fmt_pct(worst_reg.get('revenue_share_pct', 0))} share) compared to {fmt_currency(best_reg['revenue'], currency)} in {best_reg['name']}.",
            })

    # 5. Trends
    trends = sales.get("trends", {})
    if trends.get("available"):
        best_m = trends["best_month"]
        worst_m = trends["worst_month"]
        highlights.append({
            "category": "Trend",
            "title": "Peak Revenue Month",
            "detail": f"{best_m['period']} was the highest revenue month at {fmt_currency(best_m['revenue'], currency)}.",
        })
        if trends.get("direction") == "decreasing":
            risks.append({
                "severity": "High",
                "title": "Declining Revenue Trend",
                "detail": f"Overall revenue changed by {fmt_pct(trends.get('overall_change_pct', 0))} between the first and last recorded month. Lowest month: {worst_m['period']} ({fmt_currency(worst_m['revenue'], currency)}).",
            })
            recommendations.append({
                "priority": "High",
                "title": "Investigate Declining Monthly Sales",
                "detail": "Review product demand, pricing changes, and customer activity during declining months before committing to additional inventory.",
            })
        elif trends.get("direction") == "increasing":
            opportunities.append({
                "title": "Positive Revenue Momentum",
                "detail": f"Overall revenue grew by {fmt_pct(trends.get('overall_change_pct', 0))} across the recorded period.",
            })

    # 6. Customers
    if customers.get("available") and customers.get("mode") == "individual":
        rep_rate = customers.get("repeat_rate_pct", 0)
        highlights.append({
            "category": "Customer",
            "title": "Customer Repeat Rate",
            "detail": f"{customers['repeat_customers']} of {customers['unique_customers']} unique customers ({fmt_pct(rep_rate)}) placed more than one order.",
        })
        if rep_rate < 30:
            opportunities.append({
                "title": "Customer Retention Opportunity",
                "detail": f"Repeat purchase rate is {fmt_pct(rep_rate)}. Increasing repeat orders from existing buyers can grow revenue without increasing acquisition cost.",
            })
            recommendations.append({
                "priority": "Medium",
                "title": "Launch Repeat-Purchase Incentives",
                "detail": "Introduce targeted follow-up offers or loyalty rewards for one-time buyers.",
            })

    if not recommendations:
        recommendations.append({
            "priority": "Low",
            "title": "Continue Monitoring Performance",
            "detail": "No critical risk thresholds were triggered in the current dataset. Continue tracking monthly trends and margins.",
        })

    # Sort recommendations High -> Medium -> Low
    order = {"High": 0, "Medium": 1, "Low": 2}
    recommendations.sort(key=lambda r: order.get(r["priority"], 3))

    return sanitize_for_json({
        "highlights": highlights,
        "risks": risks,
        "opportunities": opportunities,
        "recommendations": recommendations,
    })
