import csv
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from backend.services.analytics_engine import (
    compute_customer_analytics,
    compute_product_analytics,
    compute_profit_analytics,
    compute_revenue_analytics,
    compute_sales_analytics,
    compute_summary_kpis,
)
from backend.services.insight_generator import generate_insights
from backend.utils.helpers import fmt_currency, fmt_number, fmt_pct


def _styled_table(data: List[List[str]], col_widths=None) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111111")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D4D4D4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F7F7")]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return tbl


def generate_pdf_report(
    df: pd.DataFrame,
    meta: Dict[str, Any],
    output_path: Path,
    currency: str = "₹",
) -> Path:
    """Generate a clean monochromatic PDF business performance report."""
    # ReportLab built-in Helvetica doesn't support ₹ glyph cleanly; use "Rs. " for PDF safety
    pdf_cur = "Rs. " if currency == "₹" else f"{currency} "

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title="Business Performance Report",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleMono",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=colors.HexColor("#0A0A0A"),
        spaceAfter=4,
        alignment=0,
    )
    subtitle_style = ParagraphStyle(
        "SubMono",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        textColor=colors.HexColor("#666666"),
        spaceAfter=14,
    )
    h2_style = ParagraphStyle(
        "H2Mono",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        textColor=colors.HexColor("#111111"),
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyMono",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=13.5,
        textColor=colors.HexColor("#222222"),
        spaceAfter=4,
    )

    kpis = compute_summary_kpis(df)
    sales = compute_sales_analytics(df)
    rev = compute_revenue_analytics(df)
    prof = compute_profit_analytics(df)
    prods = compute_product_analytics(df)
    cust = compute_customer_analytics(df)
    insights = generate_insights(df, pdf_cur)

    story: List[Any] = []
    story.append(Paragraph("Business Performance &amp; Decision Support Report", title_style))
    gen_time = datetime.now().strftime("%Y-%m-%d %H:%M")
    story.append(Paragraph(
        f"Source Dataset: {meta.get('filename', 'Uploaded CSV')} &nbsp;|&nbsp; Generated: {gen_time}",
        subtitle_style,
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#111111")))
    story.append(Spacer(1, 10))

    # 1. Executive Summary
    story.append(Paragraph("1. Executive Summary", h2_style))
    kpi_rows = [["Metric", "Value"]]
    if kpis.get("total_revenue") is not None:
        kpi_rows.append(["Total Revenue", fmt_currency(kpis["total_revenue"], pdf_cur)])
    if kpis.get("total_profit") is not None:
        kpi_rows.append(["Total Profit", fmt_currency(kpis["total_profit"], pdf_cur)])
    if kpis.get("profit_margin_pct") is not None:
        kpi_rows.append(["Profit Margin", fmt_pct(kpis["profit_margin_pct"])])
    kpi_rows.append(["Total Orders", fmt_number(kpis["total_orders"])])
    if kpis.get("units_sold") is not None:
        kpi_rows.append(["Units Sold", fmt_number(kpis["units_sold"])])
    if kpis.get("average_order_value") is not None:
        kpi_rows.append(["Average Order Value", fmt_currency(kpis["average_order_value"], pdf_cur)])
    story.append(_styled_table(kpi_rows, col_widths=[8.5 * cm, 8.5 * cm]))

    # 2. Dataset Overview
    story.append(Paragraph("2. Dataset Overview", h2_style))
    val = meta.get("validation", {})
    story.append(Paragraph(
        f"Raw rows: <b>{val.get('total_rows', len(df))}</b> | "
        f"Cleaned rows: <b>{val.get('cleaned_rows', len(df))}</b> | "
        f"Columns: <b>{val.get('total_columns', len(df.columns))}</b> | "
        f"Duplicates removed: <b>{val.get('duplicate_rows', 0)}</b> | "
        f"Missing cells: <b>{val.get('total_missing_cells', 0)}</b>.",
        body_style,
    ))
    if kpis.get("date_range"):
        story.append(Paragraph(
            f"Recorded period: <b>{kpis['date_range']['start']}</b> to <b>{kpis['date_range']['end']}</b>.",
            body_style,
        ))

    # 3. Sales Performance & Monthly Trends
    if sales.get("monthly"):
        story.append(Paragraph("3. Sales Performance &amp; Monthly Trends", h2_style))
        m_rows = [["Month", "Orders", "Revenue", "Profit", "MoM Growth"]]
        for m in sales["monthly"][-12:]:
            m_rows.append([
                m["period"],
                str(m["orders"]),
                fmt_currency(m["revenue"], pdf_cur),
                fmt_currency(m["profit"], pdf_cur) if m.get("profit") is not None else "-",
                fmt_pct(m["growth_pct"]) if m.get("growth_pct") is not None else "-",
            ])
        story.append(_styled_table(m_rows, col_widths=[3.2 * cm, 2.2 * cm, 4.2 * cm, 4.2 * cm, 3.2 * cm]))

    # 4. Revenue by Category / Region
    if rev.get("available") and (rev.get("by_category") or rev.get("by_region")):
        story.append(Paragraph("4. Revenue Distribution", h2_style))
        if rev.get("by_category"):
            c_rows = [["Category", "Revenue", "Share %", "Orders"]]
            for c in rev["by_category"][:10]:
                c_rows.append([c["name"], fmt_currency(c["revenue"], pdf_cur), fmt_pct(c.get("revenue_share_pct", 0)), str(c["orders"])])
            story.append(_styled_table(c_rows, col_widths=[6.0 * cm, 4.5 * cm, 3.5 * cm, 3.0 * cm]))
            story.append(Spacer(1, 8))
        if rev.get("by_region"):
            r_rows = [["Region", "Revenue", "Share %", "Orders"]]
            for r in rev["by_region"][:10]:
                r_rows.append([r["name"], fmt_currency(r["revenue"], pdf_cur), fmt_pct(r.get("revenue_share_pct", 0)), str(r["orders"])])
            story.append(_styled_table(r_rows, col_widths=[6.0 * cm, 4.5 * cm, 3.5 * cm, 3.0 * cm]))

    # 5. Profitability Analysis
    if prof.get("available"):
        story.append(Paragraph("5. Profitability Analysis", h2_style))
        story.append(Paragraph(
            f"Total Profit: <b>{fmt_currency(prof['total_profit'], pdf_cur)}</b> | "
            f"Average Profit per Record: <b>{fmt_currency(prof['average_profit'], pdf_cur)}</b> | "
            f"Loss-making products: <b>{len(prof.get('loss_making_products', []))}</b>.",
            body_style,
        ))

    # 6. Product Performance
    if prods.get("available") and prods.get("top_10"):
        story.append(Paragraph("6. Product Performance (Top 10)", h2_style))
        p_rows = [["Product", "Revenue", "Share %", "Profit", "Margin %"]]
        for p in prods["top_10"]:
            p_rows.append([
                p["name"][:32],
                fmt_currency(p.get("revenue"), pdf_cur) if p.get("revenue") is not None else "-",
                fmt_pct(p.get("revenue_share_pct", 0)) if p.get("revenue_share_pct") is not None else "-",
                fmt_currency(p.get("profit"), pdf_cur) if p.get("profit") is not None else "-",
                fmt_pct(p.get("margin_pct")) if p.get("margin_pct") is not None else "-",
            ])
        story.append(_styled_table(p_rows, col_widths=[5.5 * cm, 3.4 * cm, 2.5 * cm, 3.2 * cm, 2.4 * cm]))

    # 7. Customer Analysis
    if cust.get("available"):
        story.append(Paragraph("7. Customer Analysis", h2_style))
        if cust.get("mode") == "individual":
            story.append(Paragraph(
                f"Unique Customers: <b>{cust['unique_customers']}</b> | "
                f"Repeat Customers: <b>{cust['repeat_customers']}</b> ({fmt_pct(cust['repeat_rate_pct'])}) | "
                f"Avg Frequency: <b>{cust['avg_purchase_frequency']}</b> orders.",
                body_style,
            ))
        else:
            story.append(Paragraph(
                f"Aggregate customer cohort metrics — Start: <b>{cust.get('customers_start')}</b>, "
                f"New: <b>{cust.get('customers_new')}</b>, End: <b>{cust.get('customers_end')}</b>, "
                f"Retention: <b>{fmt_pct(cust.get('retention_pct')) if cust.get('retention_pct') is not None else 'N/A'}</b>.",
                body_style,
            ))

    # 8. Risks, Opportunities & Recommendations
    story.append(Paragraph("8. Business Risks", h2_style))
    if insights["risks"]:
        for r in insights["risks"]:
            story.append(Paragraph(f"• <b>[{r['severity']}] {r['title']}:</b> {r['detail']}", body_style))
    else:
        story.append(Paragraph("No critical risks triggered by the current dataset.", body_style))

    story.append(Paragraph("9. Growth Opportunities", h2_style))
    if insights["opportunities"]:
        for o in insights["opportunities"]:
            story.append(Paragraph(f"• <b>{o['title']}:</b> {o['detail']}", body_style))
    else:
        story.append(Paragraph("Continue tracking performance trends to uncover expansion opportunities.", body_style))

    story.append(Paragraph("10. Strategic Recommendations", h2_style))
    for rec in insights["recommendations"]:
        story.append(Paragraph(f"• <b>[{rec['priority']}] {rec['title']}:</b> {rec['detail']}", body_style))

    # Disclaimer footer
    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CCCCCC")))
    story.append(Paragraph(
        "All figures in this report were calculated locally from the uploaded CSV using Python &amp; Pandas. "
        "No external AI APIs or fabricated data were used.",
        ParagraphStyle("Foot", parent=body_style, fontSize=7.5, textColor=colors.HexColor("#777777")),
    ))

    doc.build(story)
    return output_path


def generate_csv_summary(df: pd.DataFrame, output_path: Path, report_type: str = "products") -> Path:
    """Export analytical summary tables as CSV."""
    if report_type == "products":
        data = compute_product_analytics(df).get("products", [])
    elif report_type == "monthly":
        data = compute_sales_analytics(df).get("monthly", [])
    elif report_type == "regions":
        data = compute_revenue_analytics(df).get("by_region", [])
    elif report_type == "categories":
        data = compute_revenue_analytics(df).get("by_category", [])
    elif report_type == "customers":
        c = compute_customer_analytics(df)
        data = c.get("top_customers", []) if c.get("mode") == "individual" else []
    else:
        data = [compute_summary_kpis(df)]

    if not data:
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Message"])
            writer.writerow([f"No data available for '{report_type}' in the current dataset."])
        return output_path

    out_df = pd.DataFrame(data)
    out_df.to_csv(output_path, index=False, encoding="utf-8")
    return output_path
