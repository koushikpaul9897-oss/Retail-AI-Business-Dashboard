import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.tree import DecisionTreeRegressor

CATEGORICAL = ["Region", "Product"]
NUMBERS = ["Time_Index", "Marketing_Spend", "Lag_1"]
FEATURES = CATEGORICAL + NUMBERS
TARGET = "Units_Sold"


def add_features(df):
    """Create inputs that are known before the forecast month starts."""
    df = df.sort_values(["Region", "Product", "Month"]).copy()
    first = df["Month"].min()
    df["Time_Index"] = ((df["Month"].dt.year - first.year) * 12
                        + df["Month"].dt.month - first.month)
    sales = df.groupby(["Region", "Product"])[TARGET]
    df["Lag_1"] = sales.shift(1)    # previous month
    return df


def build_model(name):
    models = {
        "Linear Regression": LinearRegression(),
        "Decision Tree": DecisionTreeRegressor(max_depth=6, random_state=42),
        "Random Forest": RandomForestRegressor(n_estimators=200,
                                               min_samples_leaf=2,
                                               random_state=42),
    }
    encoder = ColumnTransformer(
        [("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL)],
        remainder="passthrough")
    return Pipeline([("prep", encoder), ("model", models[name])])


def scores(actual, predicted):
    mse = mean_squared_error(actual, predicted)
    return {"MAE": mean_absolute_error(actual, predicted), "MSE": mse,
            "RMSE": mse ** 0.5, "R2": r2_score(actual, predicted)}


def evaluate(df, test_months=2):
    """Train on older months and test on the latest months."""
    data = add_features(df).dropna(subset=["Lag_1"])
    months = sorted(data["Month"].unique())
    if len(months) < test_months + 3:
        raise ValueError("At least 6 months of data are needed.")
    cut = months[-test_months]
    train, test = data[data["Month"] < cut], data[data["Month"] >= cut]

    results = {"Baseline (last month)": scores(test[TARGET], test["Lag_1"])}
    predictions = test[["Month", "Region", "Product", TARGET]].copy()
    for name in ["Linear Regression", "Decision Tree", "Random Forest"]:
        model = build_model(name).fit(train[FEATURES], train[TARGET])
        predictions[name] = model.predict(test[FEATURES])
        results[name] = scores(test[TARGET], predictions[name])
    return pd.DataFrame(results).T, predictions


def forecast_next_month(df, name):
    """Forecast units, revenue and profit for the month after the data ends."""
    nxt = df["Month"].max() + pd.DateOffset(months=1)
    last = df[df["Month"] == df["Month"].max()].copy()
    last["Month"] = nxt          # price and planned costs stay unchanged
    last[TARGET] = float("nan")
    full = add_features(pd.concat([df, last], ignore_index=True))
    train = full[full["Month"] < nxt].dropna(subset=["Lag_1"])
    future = full[full["Month"] == nxt].dropna(subset=["Lag_1"])
    if len(train) < 10 or future.empty:
        raise ValueError("Not enough history to make a forecast.")
    model = build_model(name).fit(train[FEATURES], train[TARGET])
    out = future[["Month", "Region", "Product"]].copy()
    out["Units"] = model.predict(future[FEATURES]).clip(min=0).round()
    out["Revenue"] = out["Units"] * future["Unit_Price"]
    out["Net_Profit"] = (out["Units"]
                         * (future["Unit_Price"] - future["Unit_Cost"])
                         - future["Operating_Expense"]
                         - future["Marketing_Spend"])
    return out
