from flask import Blueprint, jsonify

from backend.services.analytics_engine import (
    compute_customer_analytics,
    compute_product_analytics,
    compute_profit_analytics,
    compute_revenue_analytics,
    compute_sales_analytics,
)
from backend.services.state import store
from backend.utils.helpers import sanitize_for_json

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


def _require_dataset():
    if not store.has_dataset():
        return jsonify({"loaded": False, "error": "No dataset uploaded."}), 404
    return None


@analytics_bp.route("/sales", methods=["GET"])
def analytics_sales():
    err = _require_dataset()
    if err:
        return err
    return jsonify(sanitize_for_json(compute_sales_analytics(store.cleaned_df))), 200


@analytics_bp.route("/revenue", methods=["GET"])
def analytics_revenue():
    err = _require_dataset()
    if err:
        return err
    return jsonify(sanitize_for_json(compute_revenue_analytics(store.cleaned_df))), 200


@analytics_bp.route("/profit", methods=["GET"])
def analytics_profit():
    err = _require_dataset()
    if err:
        return err
    return jsonify(sanitize_for_json(compute_profit_analytics(store.cleaned_df))), 200


@analytics_bp.route("/products", methods=["GET"])
def analytics_products():
    err = _require_dataset()
    if err:
        return err
    return jsonify(sanitize_for_json(compute_product_analytics(store.cleaned_df))), 200


@analytics_bp.route("/customers", methods=["GET"])
def analytics_customers():
    err = _require_dataset()
    if err:
        return err
    return jsonify(sanitize_for_json(compute_customer_analytics(store.cleaned_df))), 200
