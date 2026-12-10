"""AI Summary Generation and Retrieval Routes."""

from flask import Blueprint, current_app, g, jsonify, request
from models.schemas import new_summary_record
from services.groq_service import AIServiceError
from utils.auth import check_ownership, require_auth

summaries_bp = Blueprint("summaries", __name__, url_prefix="/api/summaries")


@summaries_bp.post("/generate")
@require_auth
def generate_summary():
    data = request.get_json(silent=True) or {}
    material_id = (data.get("material_id") or "").strip()
    if not material_id:
        return jsonify({"error": "material_id is required.", "code": "VALIDATION_ERROR"}), 400

    material = current_app.storage.get("materials", material_id)
    if not material:
        return jsonify({"error": "Study material not found."}), 404
    if not check_ownership(material, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    try:
        structured = current_app.ai_service.generate_summary(
            material_text=material.get("extracted_text", ""),
            title=material.get("title", "Study Material"),
        )
    except AIServiceError as exc:
        return jsonify({"error": exc.message, "code": exc.code}), exc.status_code

    record = new_summary_record(
        user_id=g.user_id,
        material_id=material_id,
        material_title=material.get("title", "Study Material"),
        structured_summary=structured,
        model_used=current_app.ai_service.model,
    )
    current_app.storage.insert("summaries", record["id"], record)
    return jsonify({"summary": record}), 201


@summaries_bp.get("")
@require_auth
def list_summaries():
    material_id = request.args.get("material_id", "").strip()
    items = current_app.storage.list_by_field("summaries", "user_id", g.user_id)
    if material_id:
        items = [s for s in items if s.get("material_id") == material_id]
    return jsonify({"summaries": items}), 200


@summaries_bp.get("/<summary_id>")
@require_auth
def get_summary(summary_id: str):
    item = current_app.storage.get("summaries", summary_id)
    if not item:
        return jsonify({"error": "Summary not found."}), 404
    if not check_ownership(item, g.user_id):
        return jsonify({"error": "Access denied."}), 403
    return jsonify({"summary": item}), 200
