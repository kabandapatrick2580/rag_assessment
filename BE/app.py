"""
Application factory + entry point for the RAG backend.

Run locally:
    python app.py
or:
    flask --app app run --debug
"""

import logging
import os

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from database import db


def configure_logging() -> None:
    """Simple, readable logging to stdout."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def create_app(config_object: type = Config) -> Flask:
    """Build and configure the Flask application."""
    configure_logging()
    logger = logging.getLogger(__name__)

    app = Flask(__name__)
    app.config.from_object(config_object)

    # Make sure the runtime directories exist.
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["CHROMA_DIR"], exist_ok=True)

    # Enable CORS for all routes (handy for a separate frontend).
    CORS(app)

    # Initialise the database and create tables on first run.
    db.init_app(app)
    with app.app_context():
        # Import models so SQLAlchemy registers them before create_all.
        import models  # noqa: F401

        db.create_all()
        logger.info("Database ready at %s", app.config["SQLALCHEMY_DATABASE_URI"])

    # Register blueprints.
    from routes.admin_routes import admin_bp
    from routes.chat_routes import chat_bp
    from routes.document_routes import document_bp

    app.register_blueprint(document_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(admin_bp)

    # ----- Health check + friendly root -----
    @app.route("/")
    def index():
        return jsonify(
            {
                "service": "Local RAG backend",
                "status": "ok",
                "llm_model": app.config["LLM_MODEL"],
                "embedding_model": app.config["EMBEDDING_MODEL"],
                "endpoints": [
                    "POST /api/documents/upload",
                    "GET /api/documents",
                    "DELETE /api/documents/<document_name>",
                    "POST /api/chat",
                    "GET /api/admin/unanswered-questions",
                    "GET /api/admin/unanswered-questions/<id>",
                    "PATCH /api/admin/unanswered-questions/<id>/ignore",
                    "PATCH /api/admin/unanswered-questions/<id>/resolve",
                ],
            }
        )

    @app.route("/health")
    def health():
        return jsonify({"status": "healthy"}), 200

    # ----- Global error handlers (always return clean JSON) -----
    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Resource not found."}), 404

    @app.errorhandler(405)
    def method_not_allowed(_):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(413)
    def too_large(_):
        return jsonify({"error": "Uploaded file is too large."}), 413

    @app.errorhandler(500)
    def server_error(_):
        return jsonify({"error": "Internal server error."}), 500

    return app


# Module-level app so `flask --app app run` works.
app = create_app()


if __name__ == "__main__":
    # 0.0.0.0 so it's reachable from other machines/containers if needed.
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=Config.DEBUG)
