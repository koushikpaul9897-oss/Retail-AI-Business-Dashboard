import io
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis import kpi_summary
from src.model import evaluate, forecast_next_month
from src.preprocess import clean_data, load_data
from src.recommend import recommendations

DATA = ROOT / "data" / "retail_sales.csv"


@pytest.fixture
def df():
    return clean_data(load_data(DATA))


def test_load():                       # TC01
    assert len(load_data(DATA)) == 30


def test_missing_column():             # TC02
    with pytest.raises(ValueError):
        load_data(io.StringIO("Month,Region\n2025-01-01,East\n"))


def test_empty_file():                 # TC03
    header = ",".join(load_data(DATA).columns)
    with pytest.raises(ValueError):
        load_data(io.StringIO(header + "\n"))


def test_row_count(df):       # TC04
    assert len(df) == 30


def test_no_missing_values(df):        # TC05
    assert df.isna().sum().sum() == 0


def test_revenue_and_margin(df):       # TC06, TC07
    assert (df["Revenue"] == df["Units_Sold"] * df["Unit_Price"]).all()
    k = kpi_summary(df)
    assert k["Profit Margin %"] == pytest.approx(
        100 * k["Net Profit"] / k["Total Revenue"])


def test_model_metrics(df):            # TC08
    metrics, _ = evaluate(df)
    assert (metrics["MAE"] >= 0).all()


def test_forecast(df):                 # TC09
    out = forecast_next_month(df, "Linear Regression")
    assert len(out) == 5 and (out["Units"] >= 0).all()


def test_short_history(df):            # TC10
    short = df[df["Month"] >= pd.Timestamp("2025-10-01")]
    with pytest.raises(ValueError):
        evaluate(short)


def test_recommendations(df):          # TC11
    assert all(p in ("High", "Medium", "Low")
               for p, _, _ in recommendations(df))


def test_dashboard_runs(monkeypatch):  # TC12
    from streamlit.testing.v1 import AppTest
    monkeypatch.chdir(ROOT)
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception and len(at.metric) >= 4
