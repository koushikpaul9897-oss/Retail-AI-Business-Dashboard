from typing import Any, Dict, List

from backend.services.intent_classifier import OUT_OF_SCOPE_MESSAGE
from backend.utils.helpers import fmt_currency, fmt_number, fmt_pct


def _md_table(headers: List[str], rows: List[List[str]]) -> str:
    head = "| " + " | ".join(headers) + " |"
    sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    body = ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join([head, sep] + body)


def generate_response(result: Dict[str, Any], currency: str = "₹") -> str:
    """Convert verified Pandas calculation output into clear Markdown prose."""
    intent = result.get("intent")

    if intent == "out_of_scope":
        return OUT_OF_SCOPE_MESSAGE

    if intent == "greeting":
        return (
            "Hello! I am your local **Business Intelligence Assistant**. "
            "Every answer is calculated directly from your uploaded CSV using Python and Pandas.\n\n"
            "You can ask me:\n"
            "- What is my total revenue and profit?\n"
            "- Which product generated the highest revenue?\n"
            "- Compare two products (or say *\"Compare it with the second-best product\"*)\n"
            "- Which products are underperforming?\n"
            "- Analyse monthly sales trends\n"
            "- Identify business risks and growth opportunities\n"
            "- Generate a complete business performance report"
        )

    if intent == "total_revenue":
        k = result["kpis"]
        if k.get("total_revenue") is None:
            return "I cannot calculate total revenue because your dataset is missing a **revenue / sales** column (and does not have both **quantity** and **unit price**)."
        lines = [
            f"Your total recorded revenue is **{fmt_currency(k['total_revenue'], currency)}**.",
            "",
            f"- **Total Orders:** {fmt_number(k['total_orders'])}",
            f"- **Average Revenue per Record:** {fmt_currency(k['average_revenue'], currency)}",
        ]
        if k.get("average_order_value") is not None:
            lines.append(f"- **Average Order Value (AOV):** {fmt_currency(k['average_order_value'], currency)}")
        if k.get("date_range"):
            lines.append(f"- **Date Range:** {k['date_range']['start']} to {k['date_range']['end']}")
        return "\n".join(lines)

    if intent == "total_profit":
        k = result["kpis"]
        if k.get("total_profit") is None:
            return "Profit cannot be calculated because the dataset is missing a **profit** column and insufficient **cost / unit cost** columns exist to derive it."
        lines = [
            f"Your total recorded profit is **{fmt_currency(k['total_profit'], currency)}**.",
            "",
        ]
        if k.get("profit_margin_pct") is not None:
            lines.append(f"- **Profit Margin:** {fmt_pct(k['profit_margin_pct'])}")
        if k.get("total_revenue") is not None:
            lines.append(f"- **Total Revenue:** {fmt_currency(k['total_revenue'], currency)}")
        if k.get("average_profit") is not None:
            lines.append(f"- **Average Profit per Record:** {fmt_currency(k['average_profit'], currency)}")
        return "\n".join(lines)

    if intent == "total_orders":
        k = result["kpis"]
        lines = [
            f"Your dataset records **{fmt_number(k['total_orders'])}** total orders.",
            "",
        ]
        if k.get("units_sold") is not None:
            lines.append(f"- **Total Units Sold:** {fmt_number(k['units_sold'])}")
        if k.get("average_order_value") is not None:
            lines.append(f"- **Average Order Value (AOV):** {fmt_currency(k['average_order_value'], currency)}")
        return "\n".join(lines)

    if intent in ("top_product_revenue", "top_product_sales", "top_product_profit"):
        if not result.get("available"):
            return f"Unable to compute product ranking: {result.get('reason', 'Required columns are missing.')}"
        items = result["items"]
        metric = result["metric"]
        top = items[0]
        if metric == "revenue":
            headline = f"**{top['name']}** generated the highest revenue at **{fmt_currency(top['revenue'], currency)}** ({fmt_pct(top.get('revenue_share_pct', 0))} of total)."
        elif metric == "profit":
            headline = f"**{top['name']}** generated the highest profit at **{fmt_currency(top['profit'], currency)}** ({fmt_pct(top.get('margin_pct', 0))} margin)."
        elif metric == "units":
            headline = f"**{top['name']}** sold the most units with **{fmt_number(top['units'])}** units ({fmt_pct(top.get('units_share_pct', 0))} of total)."
        else:
            headline = f"**{top['name']}** had the highest order count with **{fmt_number(top['orders'])}** orders."

        headers = ["Rank", "Product"]
        if any(i.get("revenue") is not None for i in items[:5]):
            headers.append("Revenue")
        if any(i.get("profit") is not None for i in items[:5]):
            headers.append("Profit")
        if any(i.get("units") is not None for i in items[:5]):
            headers.append("Units")

        rows = []
        for idx, p in enumerate(items[:5], start=1):
            r = [str(idx), p["name"]]
            if "Revenue" in headers:
                r.append(fmt_currency(p.get("revenue"), currency) if p.get("revenue") is not None else "—")
            if "Profit" in headers:
                r.append(fmt_currency(p.get("profit"), currency) if p.get("profit") is not None else "—")
            if "Units" in headers:
                r.append(fmt_number(p.get("units")) if p.get("units") is not None else "—")
            rows.append(r)

        return f"{headline}\n\n{_md_table(headers, rows)}\n\n*You can ask \"How much?\" or \"Compare it with the second-best product.\"* "

    if intent == "followup_amount":
        ent = result["entity"]
        metric = result["metric"]
        name = ent.get("name", "This item")
        if metric == "profit" and ent.get("profit") is not None:
            extra = f" ({fmt_pct(ent.get('margin_pct'))} margin)" if ent.get("margin_pct") is not None else ""
            return f"**{name}** generated **{fmt_currency(ent['profit'], currency)}** in profit{extra}."
        if metric == "units" and ent.get("units") is not None:
            return f"**{name}** sold **{fmt_number(ent['units'])}** units."
        if ent.get("revenue") is not None:
            return f"**{name}** generated **{fmt_currency(ent['revenue'], currency)}** in revenue ({fmt_pct(ent.get('revenue_share_pct', 0))} of total)."
        return f"**{name}** recorded **{fmt_number(ent.get('orders', 0))}** orders."

    if intent == "compare_products":
        if not result.get("available"):
            return result.get("reason", "Unable to compare products.")
        a, b = result["first"], result["second"]
        rows = []
        if a.get("revenue") is not None or b.get("revenue") is not None:
            ra, rb = a.get("revenue") or 0, b.get("revenue") or 0
            diff = ra - rb
            rows.append(["Revenue", fmt_currency(ra, currency), fmt_currency(rb, currency), fmt_currency(diff, currency)])
        if a.get("profit") is not None or b.get("profit") is not None:
            pa, pb = a.get("profit") or 0, b.get("profit") or 0
            diff = pa - pb
            rows.append(["Profit", fmt_currency(pa, currency), fmt_currency(pb, currency), fmt_currency(diff, currency)])
        if a.get("margin_pct") is not None or b.get("margin_pct") is not None:
            ma, mb = a.get("margin_pct") or 0, b.get("margin_pct") or 0
            rows.append(["Profit Margin", fmt_pct(ma), fmt_pct(mb), fmt_pct(ma - mb)])
        if a.get("units") is not None or b.get("units") is not None:
            ua, ub = a.get("units") or 0, b.get("units") or 0
            rows.append(["Units Sold", fmt_number(ua), fmt_number(ub), fmt_number(ua - ub)])
        rows.append(["Orders", fmt_number(a.get("orders", 0)), fmt_number(b.get("orders", 0)), fmt_number(a.get("orders", 0) - b.get("orders", 0))])

        table = _md_table(["Metric", a["name"], b["name"], "Difference (A − B)"], rows)
        return f"Here is the calculated comparison between **{a['name']}** and **{b['name']}**:\n\n{table}"

    if intent == "underperforming_products":
        if not result.get("available"):
            return result.get("reason", "Product column is missing.")
        under = result.get("underperforming", [])
        loss = result.get("loss_making", [])
        if not under and not loss:
            return "No underperforming or loss-making products were identified in the current dataset."
        parts = []
        if loss:
            rows = [[p["name"], fmt_currency(p.get("revenue"), currency), fmt_currency(p.get("profit"), currency), fmt_pct(p.get("margin_pct"))] for p in loss]
            parts.append("**Loss-Making Products (Negative Profit):**\n\n" + _md_table(["Product", "Revenue", "Profit", "Margin"], rows))
        if under:
            rows = [[p["name"], fmt_currency(p.get("revenue"), currency) if p.get("revenue") is not None else "—", fmt_pct(p.get("revenue_share_pct", 0))] for p in under[:6]]
            parts.append("**Lowest-Revenue Products:**\n\n" + _md_table(["Product", "Revenue", "Share"], rows))
        return "\n\n".join(parts)

    if intent == "top_region":
        if not result.get("available"):
            return "Regional analysis is unavailable because no **region** column (or revenue column) was detected in your dataset."
        regions = result["regions"]
        top = regions[0]
        rows = [[r["name"], fmt_currency(r.get("revenue"), currency), fmt_pct(r.get("revenue_share_pct", 0)), fmt_currency(r.get("profit"), currency) if r.get("profit") is not None else "—"] for r in regions]
        return f"**{top['name']}** is the best-performing region with **{fmt_currency(top['revenue'], currency)}** ({fmt_pct(top.get('revenue_share_pct', 0))} share).\n\n{_md_table(['Region', 'Revenue', 'Share', 'Profit'], rows)}"

    if intent == "category_performance":
        if not result.get("available"):
            return "Category analysis is unavailable because no **category** column was detected in your dataset."
        cats = result["categories"]
        top = cats[0]
        rows = [[c["name"], fmt_currency(c.get("revenue"), currency), fmt_pct(c.get("revenue_share_pct", 0)), fmt_currency(c.get("profit"), currency) if c.get("profit") is not None else "—"] for c in cats]
        return f"**{top['name']}** leads categories with **{fmt_currency(top['revenue'], currency)}** ({fmt_pct(top.get('revenue_share_pct', 0))} share).\n\n{_md_table(['Category', 'Revenue', 'Share', 'Profit'], rows)}"

    if intent in ("best_month", "monthly_trends"):
        sales = result["sales"]
        monthly = sales.get("monthly", [])
        trends = sales.get("trends", {})
        if not monthly:
            return "Monthly trend analysis is unavailable because the dataset is missing a valid **date** or **revenue** column."
        if intent == "best_month" and trends.get("available"):
            best = trends["best_month"]
            worst = trends["worst_month"]
            return (
                f"Your best-performing month was **{best['period']}** with **{fmt_currency(best['revenue'], currency)}** in revenue.\n"
                f"Your lowest month was **{worst['period']}** with **{fmt_currency(worst['revenue'], currency)}**."
            )
        rows = []
        for m in monthly[-12:]:
            g = fmt_pct(m["growth_pct"]) if m.get("growth_pct") is not None else "—"
            p = fmt_currency(m["profit"], currency) if m.get("profit") is not None else "—"
            rows.append([m["period"], fmt_currency(m["revenue"], currency), p, g])
        summary = f"Monthly revenue trend is **{trends.get('direction', 'unavailable')}**"
        if trends.get("overall_change_pct") is not None:
            summary += f" (overall change: **{fmt_pct(trends['overall_change_pct'])}**)."
        else:
            summary += "."
        fc_text = ""
        fc = sales.get("forecast", {})
        if fc.get("available"):
            fc_rows = [[x["period"], fmt_currency(x["predicted_revenue"], currency)] for x in fc["predictions"]]
            fc_text = f"\n\n**Statistical Forecast** *(linear trend, R² = {fc['r2_score']})*:\n\n{_md_table(['Month', 'Projected Revenue'], fc_rows)}"
        return f"{summary}\n\n{_md_table(['Month', 'Revenue', 'Profit', 'MoM Growth'], rows)}{fc_text}"

    if intent == "customer_insights":
        c = result["customers"]
        if not c.get("available"):
            return f"Customer insights are unavailable: {c.get('reason')}"
        if c.get("mode") == "aggregate":
            return (
                "Individual customer IDs/names are not in this CSV. Here are the aggregate cohort metrics:\n\n"
                f"- **Starting Customers:** {fmt_number(c['customers_start'])}\n"
                f"- **New Customers:** {fmt_number(c['customers_new'])}\n"
                f"- **Ending Customers:** {fmt_number(c['customers_end'])}\n"
                + (f"- **Retention Rate:** {fmt_pct(c['retention_pct'])}\n" if c.get("retention_pct") is not None else "")
                + (f"- **Average Rating:** {c['avg_rating']:.2f} / 5" if c.get("avg_rating") is not None else "")
            )
        lines = [
            f"- **Unique Customers:** {fmt_number(c['unique_customers'])}",
            f"- **Repeat Customers:** {fmt_number(c['repeat_customers'])} ({fmt_pct(c['repeat_rate_pct'])})",
            f"- **Average Purchase Frequency:** {c['avg_purchase_frequency']} orders",
        ]
        if c.get("avg_customer_spend") is not None:
            lines.append(f"- **Average Customer Spend:** {fmt_currency(c['avg_customer_spend'], currency)}")
        top = c.get("top_customers", [])[:5]
        table = ""
        if top:
            rows = [[x["customer"], fmt_number(x["orders"]), fmt_currency(x.get("total_spend"), currency) if x.get("total_spend") is not None else "—"] for x in top]
            table = "\n\n**Top Customers:**\n\n" + _md_table(["Customer", "Orders", "Total Spend"], rows)
        return "Here is your customer analysis:\n\n" + "\n".join(lines) + table

    if intent == "risks":
        risks = result["insights"].get("risks", [])
        if not risks:
            return "No critical performance risks were triggered by the automated threshold checks on this dataset."
        lines = ["**Identified Business Risks (from calculated metrics):**", ""]
        for r in risks:
            lines.append(f"- **[{r['severity']}] {r['title']}:** {r['detail']}")
        return "\n".join(lines)

    if intent == "opportunities":
        ins = result["insights"]
        opps = ins.get("opportunities", [])
        recs = ins.get("recommendations", [])
        lines = []
        if opps:
            lines.append("**Growth Opportunities:**\n")
            for o in opps:
                lines.append(f"- **{o['title']}:** {o['detail']}")
            lines.append("")
        if recs:
            lines.append("**Strategic Recommendations:**\n")
            for r in recs:
                lines.append(f"- **[{r['priority']}] {r['title']}:** {r['detail']}")
        return "\n".join(lines) if lines else "Continue monitoring performance metrics."

    if intent == "full_report":
        k = result["kpis"]
        ins = result["insights"]
        lines = [
            "### Executive Business Performance Report",
            "",
            f"- **Total Revenue:** {fmt_currency(k['total_revenue'], currency) if k.get('total_revenue') is not None else 'N/A'}",
            f"- **Total Profit:** {fmt_currency(k['total_profit'], currency) if k.get('total_profit') is not None else 'N/A'}",
            f"- **Profit Margin:** {fmt_pct(k['profit_margin_pct']) if k.get('profit_margin_pct') is not None else 'N/A'}",
            f"- **Total Orders:** {fmt_number(k['total_orders'])}",
            f"- **Units Sold:** {fmt_number(k['units_sold']) if k.get('units_sold') is not None else 'N/A'}",
            f"- **Average Order Value:** {fmt_currency(k['average_order_value'], currency) if k.get('average_order_value') is not None else 'N/A'}",
            "",
        ]
        if ins.get("highlights"):
            lines.append("#### Key Highlights")
            for h in ins["highlights"][:5]:
                lines.append(f"- **{h['title']}:** {h['detail']}")
            lines.append("")
        if ins.get("risks"):
            lines.append("#### Key Risks")
            for r in ins["risks"][:4]:
                lines.append(f"- **[{r['severity']}] {r['title']}:** {r['detail']}")
            lines.append("")
        if ins.get("recommendations"):
            lines.append("#### Strategic Recommendations")
            for r in ins["recommendations"][:4]:
                lines.append(f"- **[{r['priority']}] {r['title']}:** {r['detail']}")
        return "\n".join(lines)

    return OUT_OF_SCOPE_MESSAGE
