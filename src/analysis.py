def kpi_summary(df):
    """Headline KPIs for the selected data."""
    revenue = df["Revenue"].sum()
    profit = df["Net_Profit"].sum()
    start = df["Customers_Start"].sum()
    retained = df["Customers_End"].sum() - df["Customers_New"].sum()
    return {
        "Total Revenue": revenue,
        "Units Sold": df["Units_Sold"].sum(),
        "Net Profit": profit,
        "Profit Margin %": 100 * profit / revenue if revenue else 0,
        "Operating Expense": df["Operating_Expense"].sum(),
        "Retention %": 100 * retained / start if start else 0,
        "Avg Rating": df["Customer_Rating"].mean(),
    }


def group_summary(df, column):
    """Totals by Product, Region or Category."""
    out = df.groupby(column).agg(
        Units=("Units_Sold", "sum"), Revenue=("Revenue", "sum"),
        Net_Profit=("Net_Profit", "sum"), Rating=("Customer_Rating", "mean"))
    out["Margin_%"] = 100 * out["Net_Profit"] / out["Revenue"]
    return out.sort_values("Revenue", ascending=False)


def monthly_summary(df):
    out = df.groupby("Month")[["Units_Sold", "Revenue", "Net_Profit"]].sum()
    out["Growth_%"] = out["Revenue"].pct_change() * 100
    return out


def yearly_summary(df):
    out = df.groupby(df["Month"].dt.year)[["Revenue", "Net_Profit"]].sum()
    out["Growth_%"] = out["Revenue"].pct_change() * 100
    return out
