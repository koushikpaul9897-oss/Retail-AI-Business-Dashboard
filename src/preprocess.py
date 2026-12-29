import pandas as pd

REQUIRED = ["Month", "Region", "Category", "Product", "Units_Sold",
            "Unit_Price", "Unit_Cost", "Marketing_Spend", "Operating_Expense",
            "Customer_Rating", "Customers_Start", "Customers_New",
            "Customers_End"]
NUMERIC = REQUIRED[4:]


def load_data(source):
    """Read the CSV file and check that all required columns exist."""
    df = pd.read_csv(source)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")
    if df.empty:
        raise ValueError("The file has no data rows.")
    return df


def clean_data(df):
    """Remove duplicates, fix types, fill gaps and add business columns."""
    df = df.drop_duplicates().copy()
    df["Month"] = pd.to_datetime(df["Month"], errors="coerce")
    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Rows without the key facts cannot be repaired
    df = df.dropna(subset=["Month", "Region", "Product",
                           "Units_Sold", "Unit_Price", "Unit_Cost"])
    df = df[(df["Units_Sold"] >= 0) & (df["Unit_Price"] > 0)].copy()

    # Other gaps: use the median of the same product
    for col in NUMERIC:
        median = df.groupby("Product")[col].transform("median")
        df[col] = df[col].fillna(median).fillna(0)

    df["Revenue"] = df["Units_Sold"] * df["Unit_Price"]
    df["COGS"] = df["Units_Sold"] * df["Unit_Cost"]
    df["Gross_Profit"] = df["Revenue"] - df["COGS"]
    df["Net_Profit"] = (df["Gross_Profit"] - df["Operating_Expense"]
                        - df["Marketing_Spend"])
    return df.sort_values(["Region", "Product", "Month"]).reset_index(drop=True)
