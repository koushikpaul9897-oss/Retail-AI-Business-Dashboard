import uuid
from datetime import datetime
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file

from backend.services.report_generator import generate_csv_summary, generate_pdf_report
from backend.services.state import store
from backend.utils.validators import safe_join_directory

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.route("/generate", methods=["POST"])
def generate_report():
    if not store.has_dataset():
        return jsonify({"error": "Upload a dataset before generating a report."}), 404

    payload = request.get_json(silent=True) or {}
    fmt = str(payload.get("format", "pdf")).lower()
    report_type = str(payload.get("type", "products")).lower()

    reports_dir = Path(current_app.config["REPORTS_DIR"])
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    token = uuid.uuid4().hex[:6]

    try:
        if fmt == "pdf":
            filename = f"business_report_{stamp}_{token}.pdf"
            out_path = safe_join_directory(reports_dir, filename)
            generate_pdf_report(
                df=store.cleaned_df,
                meta=store.get_metadata(),
                output_path=out_path,
                currency=store.currency_symbol,
            )
            mimetype = "application/pdf"
        elif fmt == "csv":
            allowed_types = {"products", "monthly", "regions", "categories", "customers", "summary"}
            if report_type not in allowed_types:
                return jsonify({"error": f"Invalid CSV export type: {report_type}"}), 400
            filename = f"analytics_{report_type}_{stamp}_{token}.csv"
            out_path = safe_join_directory(reports_dir, filename)
            generate_csv_summary(store.cleaned_df, out_path, report_type=report_type)
            mimetype = "text/csv"
        else:
            return jsonify({"error": "Unsupported format. Use 'pdf' or 'csv'."}), 400
    except Exception as err:
        return jsonify({"error": f"Report generation failed: {err}"}), 500

    return jsonify({
        "filename": filename,
        "format": fmt,
        "download_url": f"/api/reports/download/{filename}",
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }), 200


@reports_bp.route("/download/<filename>", methods=["GET"])
def download_report(filename: str):
    reports_dir = Path(current_app.config["REPORTS_DIR"])
    try:
        target = safe_join_directory(reports_dir, filename)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400
    if not target.exists() or not target.is_file():
        return jsonify({"error": "Report not found."}), 404
    return send_file(target, as_attachment=True, download_name=target.name)


@reports_bp.route("/settings", methods=["POST"])
def update_settings():
    payload = request.get_json(silent=True) or {}
    sym = str(payload.get("currency_symbol", "")).strip()
    if sym in ("₹", "$", "€", "£"):
        store.currency_symbol = sym
    return jsonify({"currency_symbol": store.currency_symbol}), 200
