import pandas as pd
import streamlit as st

from src.analysis import group_summary, kpi_summary, monthly_summary
from src.model import evaluate, forecast_next_month
from src.preprocess import clean_data, load_data
from src.recommend import recommendations

st.set_page_config(page_title="AI Business Dashboard", layout="wide")
st.title("Business Performance and Decision Support")
st.caption("Student demonstration. The bundled data is 30 simulated records.")

upload = st.sidebar.file_uploader("Upload a sales CSV", type="csv")
try:
    df = clean_data(load_data(upload or "data/retail_sales.csv"))
except FileNotFoundError:
    st.error("Sample file data/retail_sales.csv not found.")
    st.stop()
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as err:
    st.error(f"Could not read the file. {err}")
    st.stop()

regions = st.sidebar.multiselect("Region", sorted(df["Region"].unique()),
                                 default=sorted(df["Region"].unique()))
view = df[df["Region"].isin(regions)]
if view.empty:
    st.warning("Select at least one region.")
    st.stop()

k = kpi_summary(view)
c = st.columns(4)
c[0].metric("Revenue (Rs)", f"{k['Total Revenue']:,.0f}")
c[1].metric("Net Profit (Rs)", f"{k['Net Profit']:,.0f}")
c[2].metric("Profit Margin", f"{k['Profit Margin %']:.1f}%")
c[3].metric("Retention", f"{k['Retention %']:.1f}%")

t1, t2, t3, t4 = st.tabs(["Trends", "Products and Regions",
                          "Forecast", "Recommendations"])
with t1:
    monthly = monthly_summary(view)
    st.subheader("Monthly revenue")
    st.line_chart(monthly["Revenue"])
    st.subheader("Monthly net profit")
    st.line_chart(monthly["Net_Profit"])
with t2:
    for col in ["Product", "Region"]:
        table = group_summary(view, col)
        st.subheader(f"By {col.lower()}")
        st.bar_chart(table["Revenue"])
        st.dataframe(table.round(2))
with t3:
    name = st.selectbox("Model", ["Decision Tree", "Random Forest",
                                  "Linear Regression"])
    try:
        metrics, _ = evaluate(view)
        future = forecast_next_month(view, name)
        st.write("Test results on the last 2 months")
        st.dataframe(metrics.round(3))
        st.write(f"Forecast for {future['Month'].iloc[0]:%B %Y}")
        st.metric("Expected revenue (Rs)", f"{future['Revenue'].sum():,.0f}")
        st.metric("Expected net profit (Rs)",
                  f"{future['Net_Profit'].sum():,.0f}")
        st.dataframe(future.drop(columns="Month"), hide_index=True)
    except ValueError as err:
        st.info(str(err))
with t4:
    st.dataframe(pd.DataFrame(recommendations(view),
                              columns=["Priority", "Product", "Advice"]),
                 hide_index=True)
    st.caption("These are suggestions. A manager makes the final decision.")
