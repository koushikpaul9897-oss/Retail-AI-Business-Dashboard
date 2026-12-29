import os
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request

from backend.services.column_mapper import get_schema_options
from backend.services.csv_processor import process_and_clean, read_csv_safely
from backend.services.state import store
from backend.utils.helpers import sanitize_for_json
from backend.utils.validators import (
    MAX_UPLOAD_BYTES,
    safe_join_directory,
    sanitize_upload_filename,
)

upload_bp = Blueprint("upload", __name__, url_prefix="/api")


@upload_bp.route("/upload", methods=["POST"])
def upload_csv():
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request."}), 400
    f = request.files["file"]
    if not f or not f.filename:
        return jsonify({"error": "No file selected."}), 400

    try:
        safe_name = sanitize_upload_filename(f.filename)
    except ValueError as err:
        return jsonify({"error": str(err)}), 400

    raw_bytes = f.read()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        return jsonify({"error": f"File exceeds maximum allowed size ({MAX_UPLOAD_BYTES // (1024*1024)} MB)."}), 413
    if not raw_bytes.strip():
        return jsonify({"error": "The uploaded CSV file is empty."}), 400

    upload_dir = Path(current_app.config["UPLOAD_DIR"])
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4().hex[:12]}_{safe_name}"
    stored_path = safe_join_directory(upload_dir, stored_name)
    stored_path.write_bytes(raw_bytes)

    try:
        raw_df = read_csv_safely(stored_path)
        cleaned_df, mapping, confidence, validation = process_and_clean(raw_df)
    except Exception as err:
        stored_path.unlink(missing_ok=True)
        return jsonify({"error": f"Failed to process CSV: {err}"}), 400

    # Clean up previous uploaded file when replacing dataset
    old_path = store.stored_path
    if old_path and old_path != str(stored_path):
        try:
            Path(old_path).unlink(missing_ok=True)
        except OSError:
            pass

    store.set_dataset(
        filename=safe_name,
        stored_path=str(stored_path),
        raw_df=raw_df,
        cleaned_df=cleaned_df,
        mapping=mapping,
        mapping_confidence=confidence,
        validation_report=validation,
    )

    return jsonify(sanitize_for_json({
        "message": "Dataset uploaded and processed successfully.",
        "dataset": store.get_metadata(),
        "schema_options": get_schema_options(),
    })), 200


@upload_bp.route("/dataset", methods=["GET"])
def get_dataset():
    return jsonify(sanitize_for_json({
        **store.get_metadata(),
        "schema_options": get_schema_options(),
    })), 200


@upload_bp.route("/dataset/preview", methods=["GET"])
def get_preview():
    if not store.has_dataset() or store.raw_df is None:
        return jsonify({"error": "No dataset uploaded."}), 404
    limit = min(int(request.args.get("limit", 20)), 100)
    preview_df = store.raw_df.head(limit)
    rows = preview_df.where(preview_df.notna(), None).to_dict(orient="records")
    return jsonify(sanitize_for_json({
        "columns": list(preview_df.columns),
        "rows": rows,
        "total_rows": int(len(store.raw_df)),
        "shown_rows": int(len(preview_df)),
    })), 200


@upload_bp.route("/dataset/mapping", methods=["POST"])
def update_mapping():
    if store.raw_df is None:
        return jsonify({"error": "No dataset uploaded."}), 404
    payload = request.get_json(silent=True) or {}
    manual_map = payload.get("mapping")
    if not isinstance(manual_map, dict):
        return jsonify({"error": "Invalid mapping payload."}), 400
    try:
        cleaned_df, mapping, confidence, validation = process_and_clean(store.raw_df, manual_mapping=manual_map)
        store.update_mapping(cleaned_df, mapping, confidence, validation)
    except Exception as err:
        return jsonify({"error": f"Failed to apply column mapping: {err}"}), 400
    return jsonify(sanitize_for_json({
        "message": "Column mapping updated. Analytics and chat context have been refreshed.",
        "dataset": store.get_metadata(),
    })), 200


@upload_bp.route("/dataset", methods=["DELETE"])
def delete_dataset():
    old_path = store.clear()
    if old_path:
        try:
            Path(old_path).unlink(missing_ok=True)
        except OSError:
            pass
    return jsonify({"message": "Dataset deleted and context cleared."}), 200
