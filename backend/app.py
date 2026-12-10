
"""
StudyAI Flask Application Entry Point
Initializes Flask, CORS, storage, Groq AI and API blueprints.
"""

import logging
import os
from datetime import datetime, timezone

from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import RequestEntityTooLarge

from config import Config
from routes.analytics_routes import analytics_bp
from routes.auth_routes import auth_bp
from routes.flashcard_routes import flashcards_bp
from routes.material_routes import materials_bp
from routes.quiz_routes import quizzes_bp
from routes.schedule_routes import schedule_bp
from routes.summary_routes import summaries_bp
from services.auth_service import AuthService
from services.groq_service import GroqAIService
from services.storage_service import StorageService


def create_app(test_config=None) -> Flask:
    """Create and configure the StudyAI Flask application."""

    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["DATA_FOLDER"], exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    # Configure CORS using environment variables
    origins = [
        origin.strip()
        for origin in str(
            app.config.get("CORS_ORIGINS", "*")
        ).split(",")
        if origin.strip()
    ]

    CORS(
        app,
        resources={r"/api/*": {"origins": origins}},
        supports_credentials=True,
    )

    # Initialize storage service
    app.storage = StorageService(
        data_folder=app.config["DATA_FOLDER"],
        firebase_credentials_path=app.config.get(
            "FIREBASE_CREDENTIALS_PATH", ""
        ),
        firebase_project_id=app.config.get(
            "FIREBASE_PROJECT_ID", ""
        ),
    )

    # Initialize Groq AI service
    app.ai_service = GroqAIService(
        api_key=app.config.get("GROQ_API_KEY", ""),
        model=app.config.get(
            "GROQ_MODEL", "llama-3.3-70b-versatile"
        ),
        max_input_chars=app.config.get(
            "MAX_AI_INPUT_CHARS", 18000
        ),
    )

    # Initialize authentication service
    app.auth_service = AuthService(
        storage=app.storage,
        secret_key=app.config["SECRET_KEY"],
        token_max_age=app.config.get(
            "TOKEN_MAX_AGE_SECONDS", 7 * 24 * 60 * 60
        ),
    )

    # Register API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(materials_bp)
    app.register_blueprint(summaries_bp)
    app.register_blueprint(flashcards_bp)
    app.register_blueprint(quizzes_bp)
    app.register_blueprint(schedule_bp)
    app.register_blueprint(analytics_bp)

    # Health check endpoint
    @app.get("/api/health")
    def health():
        return jsonify(
            {
                "status": "ok",
                "service": "StudyAI Backend API",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "ai_configured": app.ai_service.is_configured,
                "ai_model": app.ai_service.model,
                "storage": app.storage.status(),
            }
        ), 200

    # Handle oversized uploads
    @app.errorhandler(RequestEntityTooLarge)
    def handle_file_too_large(_err):
        return jsonify(
            {
                "error": (
                    "Uploaded file exceeds the maximum allowed size (10 MB)."
                ),
                "code": "FILE_TOO_LARGE",
            }
        ), 413

    # Handle missing endpoints
    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify(
            {
                "error": "Endpoint not found.",
                "code": "NOT_FOUND",
            }
        ), 404

    # Handle server errors
    @app.errorhandler(500)
    def handle_server_error(err):
        app.logger.exception("Unhandled server error: %s", err)
        return jsonify(
            {
                "error": "Internal server error.",
                "code": "SERVER_ERROR",
            }
        ), 500

    return app


if __name__ == "__main__":
    application = create_app()

    port = application.config.get("PORT", 5000)

    application.run(
        host="0.0.0.0",
        port=port,
        debug=(
            application.config.get("FLASK_ENV") == "development"
        ),
    )
