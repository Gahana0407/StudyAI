"""Interactive Flashcard Generation & Progress Tracking Routes."""

from flask import Blueprint, current_app, g, jsonify, request
from models.schemas import new_flashcard_record, utc_now_iso
from services.groq_service import AIServiceError
from utils.auth import check_ownership, require_auth

flashcards_bp = Blueprint("flashcards", __name__, url_prefix="/api/flashcards")

VALID_STATUSES = {"unreviewed", "known", "needs_revision"}


@flashcards_bp.post("/generate")
@require_auth
def generate_flashcards():
    data = request.get_json(silent=True) or {}
    material_id = (data.get("material_id") or "").strip()
    topic = (data.get("topic") or "").strip()
    try:
        count = int(data.get("count", 8))
    except (TypeError, ValueError):
        count = 8

    if not material_id:
        return jsonify({"error": "material_id is required.", "code": "VALIDATION_ERROR"}), 400

    material = current_app.storage.get("materials", material_id)
    if not material:
        return jsonify({"error": "Study material not found."}), 404
    if not check_ownership(material, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    try:
        generated_cards = current_app.ai_service.generate_flashcards(
            material_text=material.get("extracted_text", ""),
            title=material.get("title", "Study Material"),
            count=count,
            topic=topic,
        )
    except AIServiceError as exc:
        return jsonify({"error": exc.message, "code": exc.code}), exc.status_code

    saved_cards = []
    for card in generated_cards:
        record = new_flashcard_record(
            user_id=g.user_id,
            material_id=material_id,
            material_title=material.get("title", "Study Material"),
            question=card["question"],
            answer=card["answer"],
            topic=card["topic"],
            difficulty=card["difficulty"],
        )
        current_app.storage.insert("flashcards", record["id"], record)
        saved_cards.append(record)

    return jsonify({"flashcards": saved_cards, "count": len(saved_cards)}), 201


@flashcards_bp.get("")
@require_auth
def list_flashcards():
    material_id = request.args.get("material_id", "").strip()
    status_filter = request.args.get("status", "").strip()
    cards = current_app.storage.list_by_field("flashcards", "user_id", g.user_id)
    if material_id:
        cards = [c for c in cards if c.get("material_id") == material_id]
    if status_filter in VALID_STATUSES:
        cards = [c for c in cards if c.get("status") == status_filter]
    return jsonify({"flashcards": cards}), 200


@flashcards_bp.put("/<flashcard_id>")
@require_auth
def update_flashcard(flashcard_id: str):
    card = current_app.storage.get("flashcards", flashcard_id)
    if not card:
        return jsonify({"error": "Flashcard not found."}), 404
    if not check_ownership(card, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip().lower()
    if new_status not in VALID_STATUSES:
        return (
            jsonify(
                {
                    "error": "Invalid status. Must be 'unreviewed', 'known', or 'needs_revision'.",
                    "code": "VALIDATION_ERROR",
                }
            ),
            400,
        )

    updated = current_app.storage.update(
        "flashcards",
        flashcard_id,
        {
            "status": new_status,
            "review_count": int(card.get("review_count", 0)) + 1,
            "updated_at": utc_now_iso(),
        },
    )
    return jsonify({"flashcard": updated}), 200
