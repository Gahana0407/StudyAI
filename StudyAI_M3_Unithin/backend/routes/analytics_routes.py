"""Performance Analytics & Weak Topic Detection Routes."""

from flask import Blueprint, current_app, g, jsonify
from services.scheduler_service import compute_user_analytics
from utils.auth import require_auth

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/overview")
@require_auth
def analytics_overview():
    data = compute_user_analytics(current_app.storage, g.user_id)
    return jsonify(
        {
            "overview": data["overview"],
            "recent_materials": data["recent_materials"],
            "recent_quizzes": data["recent_quizzes"],
            "weak_topics": data["weak_topics"],
        }
    ), 200


@analytics_bp.get("/performance")
@require_auth
def analytics_performance():
    data = compute_user_analytics(current_app.storage, g.user_id)
    return jsonify(
        {
            "overview": data["overview"],
            "performance_trend": data["performance_trend"],
            "topic_averages": data["topic_averages"],
        }
    ), 200


@analytics_bp.get("/weak-topics")
@require_auth
def analytics_weak_topics():
    data = compute_user_analytics(current_app.storage, g.user_id)
    return jsonify(
        {
            "weak_topics": data["weak_topics"],
            "topic_averages": data["topic_averages"],
        }
    ), 200
