import os
from pathlib import Path

from flask import Flask, jsonify, send_from_directory

from backend.routes.analytics import analytics_bp
from backend.routes.chatbot import chatbot_bp
from backend.routes.dashboard import dashboard_bp
from backend.routes.reports import reports_bp
from backend.routes.upload import upload_bp
from backend.utils.validators import MAX_UPLOAD_BYTES

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"
UPLOAD_DIR = BASE_DIR / "uploads"
REPORTS_DIR = BASE_DIR / "generated_reports"


def create_app() -> Flask:
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="",
    )
    app.config["UPLOAD_DIR"] = str(UPLOAD_DIR)
    app.config["REPORTS_DIR"] = str(REPORTS_DIR)
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    app.register_blueprint(upload_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(reports_bp)

    @app.route("/")
    def landing():
        return send_from_directory(FRONTEND_DIR, "landing.html")

    @app.route("/app")
    def dashboard_app():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "version": "1.0.0",
            "engine": "Python + Flask + Pandas + Scikit-learn (Local)",
        }), 200

    @app.errorhandler(413)
    def file_too_large(_err):
        return jsonify({"error": "Uploaded file is too large."}), 413

    @app.errorhandler(404)
    def not_found(err):
        return jsonify({"error": "Resource not found."}), 404

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    debug = os.environ.get("FLASK_ENV", "development") == "development"
    app.run(host=host, port=port, debug=debug)
