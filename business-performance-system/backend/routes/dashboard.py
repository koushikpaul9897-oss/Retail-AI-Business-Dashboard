from flask import Blueprint, jsonify

from backend.services.analytics_engine import compute_dashboard_charts, compute_summary_kpis
from backend.services.insight_generator import generate_insights
from backend.services.state import store
from backend.utils.helpers import sanitize_for_json

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api")


@dashboard_bp.route("/dashboard/summary", methods=["GET"])
def dashboard_summary():
    if not store.has_dataset():
        return jsonify({"loaded": False, "error": "No dataset uploaded."}), 404
    return jsonify(sanitize_for_json({
        "loaded": True,
        "dataset_id": store.dataset_id,
        "filename": store.filename,
        "kpis": compute_summary_kpis(store.cleaned_df),
    })), 200


@dashboard_bp.route("/dashboard/charts", methods=["GET"])
def dashboard_charts():
    if not store.has_dataset():
        return jsonify({"loaded": False, "error": "No dataset uploaded."}), 404
    return jsonify(sanitize_for_json({
        "loaded": True,
        "charts": compute_dashboard_charts(store.cleaned_df),
    })), 200


@dashboard_bp.route("/insights", methods=["GET"])
def get_insights():
    if not store.has_dataset():
        return jsonify({"loaded": False, "error": "No dataset uploaded."}), 404
    return jsonify(sanitize_for_json({
        "loaded": True,
        "insights": generate_insights(store.cleaned_df, currency=store.currency_symbol),
    })), 200
