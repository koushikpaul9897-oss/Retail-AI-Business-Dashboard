import math
import os
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd

DEFAULT_CURRENCY = os.environ.get("CURRENCY_SYMBOL", "₹")


def safe_float(value: Any, default: float = 0.0) -> float:
    """Convert value to a finite float or return default."""
    try:
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return default
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return default
        return num
    except (TypeError, ValueError):
        return default


def safe_round(value: Any, digits: int = 2) -> float | None:
    """Round a numeric value safely; return None if NaN/Inf/None."""
    try:
        if value is None:
            return None
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return None
        return round(num, digits)
    except (TypeError, ValueError):
        return None


def fmt_currency(value: Any, symbol: str = DEFAULT_CURRENCY, digits: int = 2) -> str:
    """Format a number as currency string."""
    num = safe_float(value, 0.0)
    sign = "-" if num < 0 else ""
    num = abs(num)
    if digits == 0:
        return f"{sign}{symbol}{num:,.0f}"
    return f"{sign}{symbol}{num:,.{digits}f}"


def fmt_number(value: Any, digits: int = 0) -> str:
    num = safe_float(value, 0.0)
    if digits == 0:
        return f"{num:,.0f}"
    return f"{num:,.{digits}f}"


def fmt_pct(value: Any, digits: int = 2) -> str:
    num = safe_float(value, 0.0)
    return f"{num:.{digits}f}%"


def sanitize_for_json(obj: Any) -> Any:
    """Recursively convert pandas/numpy/datetime types to strict JSON-safe Python values."""
    if obj is None:
        return None
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    if isinstance(obj, (pd.Timestamp, datetime, date)):
        if pd.isna(obj):
            return None
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [sanitize_for_json(item) for item in obj]
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return obj
