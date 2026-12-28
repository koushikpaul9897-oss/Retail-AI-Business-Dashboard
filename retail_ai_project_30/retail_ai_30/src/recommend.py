"""Transparent rules that turn numbers into suggested actions."""


def recommendations(df):
    months = sorted(df["Month"].unique())
    if len(months) < 6:
        return [("Low", "All", "At least 6 months are needed for advice.")]
    recent = df[df["Month"].isin(months[-3:])]
    # Only 6 months exist, so festive peaks can affect this comparison
    earlier = df[df["Month"].isin(months[-6:-3])]
    advice = []

    for product, now in recent.groupby("Product"):
        before = earlier[earlier["Product"] == product]
        old_units = before["Units_Sold"].sum()
        change = (100 * (now["Units_Sold"].sum() - old_units) / old_units
                  if old_units else 0)
        margin = 100 * now["Net_Profit"].sum() / max(now["Revenue"].sum(), 1)
        rating = now["Customer_Rating"].mean()
        start = now["Customers_Start"].sum()
        kept = now["Customers_End"].sum() - now["Customers_New"].sum()
        retention = 100 * kept / start if start else 0

        if margin < 0:
            advice.append(("High", product,
                           f"Loss-making (margin {margin:.1f}%). Review "
                           "price, cost and expenses."))
        elif margin < 12:
            advice.append(("Medium", product,
                           f"Thin margin ({margin:.1f}%). Negotiate with "
                           "suppliers or cut expenses."))
        if change <= -10:
            advice.append(("High", product,
                           f"Sales fell {abs(change):.1f}%. Check demand "
                           "before reordering."))
        elif change >= 10:
            advice.append(("Medium", product,
                           f"Sales rose {change:.1f}% on the previous 3 months. "
                           "Check for festive effect before adding stock."))
        if rating < 3.8:
            advice.append(("High", product,
                           f"Low rating ({rating:.2f}/5). Study complaints "
                           "and quality."))
        if retention < 85:
            advice.append(("Medium", product,
                           f"Retention {retention:.1f}%. Try loyalty offers."))
    if not advice:
        advice.append(("Low", "All", "No rule was triggered. Keep monitoring."))
    order = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(advice, key=lambda a: order[a[0]])
