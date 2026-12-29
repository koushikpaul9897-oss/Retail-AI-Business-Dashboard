import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from backend.services.column_mapper import CANONICAL_SCHEMA, detect_column_mapping


def read_csv_safely(source: Any) -> pd.DataFrame:
    """Read a CSV file path or buffer trying common encodings."""
    encodings = ["utf-8-sig", "utf-8", "latin-1", "cp1252"]
    last_err = None
    if isinstance(source, (str, Path)):
        raw_bytes = Path(source).read_bytes()
    else:
        raw_bytes = source.read()

    if not raw_bytes or not raw_bytes.strip():
        raise ValueError("The uploaded CSV file is empty.")

    for enc in encodings:
        try:
            text = raw_bytes.decode(enc)
            df = pd.read_csv(io.StringIO(text), skip_blank_lines=True)
            if df.empty or len(df.columns) == 0:
                raise ValueError("The CSV file contains no data rows.")
            # Clean column header whitespace
            df.columns = [str(c).strip() for c in df.columns]
            return df
        except UnicodeDecodeError as err:
            last_err = err
        except pd.errors.EmptyDataError as err:
            raise ValueError("The CSV file contains no readable data.") from err
        except pd.errors.ParserError as err:
            raise ValueError(f"Could not parse CSV format: {err}") from err
    raise ValueError(f"Could not decode CSV file encoding: {last_err}")


def _clean_numeric_series(series: pd.Series) -> Tuple[pd.Series, int]:
    """Parse numeric values stripping currency symbols/commas; return (series, invalid_count)."""
    if pd.api.types.is_numeric_dtype(series):
        before_na = int(series.isna().sum())
        cleaned = pd.to_numeric(series, errors="coerce")
        invalid = max(0, int(cleaned.isna().sum()) - before_na)
        return cleaned, invalid
    as_str = series.astype(str).str.strip()
    non_empty_mask = series.notna() & (as_str != "") & (as_str.str.lower() != "nan")
    normalized = as_str.str.replace(r"[₹$,€£,\s]", "", regex=True)
    cleaned = pd.to_numeric(normalized, errors="coerce")
    invalid = int((non_empty_mask & cleaned.isna()).sum())
    return cleaned, invalid


def _clean_date_series(series: pd.Series) -> Tuple[pd.Series, int]:
    as_str = series.astype(str).str.strip()
    non_empty_mask = series.notna() & (as_str != "") & (as_str.str.lower() != "nan")
    cleaned = pd.to_datetime(series, errors="coerce", format="mixed")
    invalid = int((non_empty_mask & cleaned.isna()).sum())
    return cleaned, invalid


def process_and_clean(
    raw_df: pd.DataFrame,
    manual_mapping: Optional[Dict[str, Optional[str]]] = None,
) -> Tuple[pd.DataFrame, Dict[str, Optional[str]], Dict[str, float], Dict[str, Any]]:
    """Validate, detect/apply column mapping, clean data, and derive supported metrics.

    Never fabricates missing information — derived columns are created ONLY when
    their prerequisite columns genuinely exist in the uploaded CSV.
    """
    auto_mapping, auto_conf, candidates = detect_column_mapping(raw_df)
    if manual_mapping:
        mapping: Dict[str, Optional[str]] = {field: None for field in CANONICAL_SCHEMA}
        confidence: Dict[str, float] = {field: 0.0 for field in CANONICAL_SCHEMA}
        for field in CANONICAL_SCHEMA:
            chosen = manual_mapping.get(field)
            if chosen and chosen in raw_df.columns:
                mapping[field] = chosen
                confidence[field] = 1.0 if chosen != auto_mapping.get(field) else auto_conf.get(field, 1.0)
            else:
                mapping[field] = None
                confidence[field] = 0.0
    else:
        mapping = auto_mapping
        confidence = auto_conf

    # Basic raw dataset stats
    raw_row_count = int(len(raw_df))
    empty_rows = int(raw_df.isna().all(axis=1).sum())
    duplicate_rows = int(raw_df.duplicated().sum())
    missing_by_col = {col: int(raw_df[col].isna().sum()) for col in raw_df.columns}
    dtypes_by_col = {col: str(raw_df[col].dtype) for col in raw_df.columns}

    # Drop completely empty rows & exact duplicates
    work = raw_df.dropna(how="all").drop_duplicates().copy()

    # Build standardized analytical DataFrame containing only present mapped fields
    std = pd.DataFrame(index=work.index)
    invalid_dates = 0
    invalid_numbers: Dict[str, int] = {}
    warnings: List[str] = []

    for field, meta in CANONICAL_SCHEMA.items():
        col = mapping.get(field)
        if not col or col not in work.columns:
            continue
        kind = meta["kind"]
        if kind == "date":
            parsed, inv = _clean_date_series(work[col])
            std[field] = parsed
            invalid_dates += inv
            if inv > 0:
                warnings.append(f"Column '{col}' had {inv} invalid date value(s) coerced to missing.")
        elif kind == "numeric":
            parsed, inv = _clean_numeric_series(work[col])
            std[field] = parsed
            if inv > 0:
                invalid_numbers[col] = inv
                warnings.append(f"Column '{col}' had {inv} invalid numeric value(s) coerced to missing.")
        else:
            cleaned_text = work[col].astype(str).str.strip()
            cleaned_text = cleaned_text.where(work[col].notna() & (cleaned_text != ""), other=pd.NA)
            std[field] = cleaned_text

    # Reconcile revenue / sales ONLY from real data
    if "revenue" not in std.columns and "sales" in std.columns:
        std["revenue"] = std["sales"]
    elif "revenue" not in std.columns and "quantity" in std.columns and "unit_price" in std.columns:
        std["revenue"] = std["quantity"] * std["unit_price"]
        if "discount" in std.columns:
            # Subtract discount only if values look like amounts (not percentages) or keep non-negative
            disc = std["discount"].fillna(0)
            if (disc.max() <= 1.0) and (disc.min() >= 0):
                std["revenue"] = std["revenue"] * (1.0 - disc)
            elif (disc.max() <= 100.0) and (disc.min() >= 0) and (disc.median() > 0) and (std["unit_price"].median() > 50):
                # Ambiguous discount: subtract directly only if discount < line total
                std["revenue"] = (std["revenue"] - disc).clip(lower=0)
        warnings.append("Derived 'revenue' from quantity × unit_price because no revenue column was mapped.")

    if "sales" not in std.columns and "revenue" in std.columns:
        std["sales"] = std["revenue"]

    # Derive total cost ONLY if missing and unit_cost + quantity exist
    if "cost" not in std.columns and "unit_cost" in std.columns and "quantity" in std.columns:
        std["cost"] = std["unit_cost"] * std["quantity"]
        warnings.append("Derived 'cost' from unit_cost × quantity.")

    # Derive profit ONLY if missing and revenue + cost exist
    if "profit" not in std.columns and "revenue" in std.columns:
        if "unit_cost" in std.columns and "quantity" in std.columns:
            gross_profit = std["revenue"] - (std["unit_cost"] * std["quantity"])
            op_exp = std["cost"].fillna(0) if ("cost" in std.columns and mapping.get("cost")) else 0
            mkt = std["marketing_spend"].fillna(0) if "marketing_spend" in std.columns else 0
            std["profit"] = gross_profit - op_exp - mkt
            warnings.append("Derived 'profit' from revenue − (unit_cost × quantity) − operating/marketing expenses.")
        elif "cost" in std.columns:
            mkt = std["marketing_spend"].fillna(0) if "marketing_spend" in std.columns else 0
            std["profit"] = std["revenue"] - std["cost"] - mkt
            warnings.append("Derived 'profit' from revenue − cost.")

    # Preserve order_date sorted if present
    if "order_date" in std.columns:
        valid_dates = std["order_date"].notna().sum()
        if valid_dates > 0:
            std = std.sort_values("order_date", na_position="last")

    std = std.reset_index(drop=True)

    # Identify missing major business fields for transparent warnings
    if "order_date" not in std.columns:
        warnings.append("No date column detected. Time-series trends and forecasting will be disabled.")
    if "revenue" not in std.columns:
        warnings.append("No revenue/sales column detected (and cannot derive from quantity × unit_price).")
    if "profit" not in std.columns:
        warnings.append("No profit column detected (and insufficient cost columns to derive it).")

    if empty_rows > 0:
        warnings.append(f"Removed {empty_rows} completely empty row(s).")
    if duplicate_rows > 0:
        warnings.append(f"Removed {duplicate_rows} exact duplicate row(s).")

    validation_report: Dict[str, Any] = {
        "total_rows": raw_row_count,
        "cleaned_rows": int(len(std)),
        "total_columns": int(len(raw_df.columns)),
        "column_names": list(raw_df.columns),
        "data_types": dtypes_by_col,
        "missing_values": missing_by_col,
        "total_missing_cells": int(sum(missing_by_col.values())),
        "empty_rows": empty_rows,
        "duplicate_rows": duplicate_rows,
        "invalid_dates": invalid_dates,
        "invalid_numbers": invalid_numbers,
        "warnings": warnings,
        "column_candidates": candidates,
        "derived_columns": [
            c for c in ["revenue", "sales", "cost", "profit"]
            if c in std.columns and not mapping.get(c)
        ],
    }

    return std, mapping, confidence, validation_report
