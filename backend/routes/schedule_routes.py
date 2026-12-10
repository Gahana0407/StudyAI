"""Adaptive 7-Day Study Schedule Routes."""

from flask import Blueprint, current_app, g, jsonify, request
from models.schemas import new_schedule_record, utc_now_iso
from services.scheduler_service import compute_user_analytics, generate_adaptive_schedule
from utils.auth import check_ownership, require_auth

schedule_bp = Blueprint("schedule", __name__, url_prefix="/api/schedule")


@schedule_bp.post("/generate")
@require_auth
def generate_schedule():
    data = request.get_json(silent=True) or {}
    try:
        daily_hours = float(data.get("daily_hours", g.current_user.get("daily_study_hours", 2.0)))
    except (TypeError, ValueError):
        daily_hours = 2.0
    daily_hours = max(0.5, min(12.0, daily_hours))

    exam_date = str(
        data.get("exam_date", g.current_user.get("target_exam_date", "")) or ""
    ).strip()
    custom_topics = data.get("topics") if isinstance(data.get("topics"), list) else []

    materials = current_app.storage.list_by_field("materials", "user_id", g.user_id)
    analytics = compute_user_analytics(current_app.storage, g.user_id)

    days, weak_topics, mode = generate_adaptive_schedule(
        ai_service=current_app.ai_service,
        materials=materials,
        analytics=analytics,
        daily_hours=daily_hours,
        exam_date=exam_date,
        custom_topics=custom_topics,
    )

    record = new_schedule_record(
        user_id=g.user_id,
        days=days,
        daily_hours=daily_hours,
        exam_date=exam_date,
        weak_topics=weak_topics,
        generation_mode=mode,
    )
    current_app.storage.insert("study_schedules", record["id"], record)
    return jsonify({"schedule": record}), 201


@schedule_bp.get("")
@require_auth
def get_schedule():
    schedules = current_app.storage.list_by_field("study_schedules", "user_id", g.user_id)
    latest = schedules[0] if schedules else None
    return jsonify({"schedule": latest, "schedules": schedules}), 200


@schedule_bp.put("/<schedule_id>/tasks/<task_id>")
@require_auth
def update_schedule_task(schedule_id: str, task_id: str):
    schedule = current_app.storage.get("study_schedules", schedule_id)
    if not schedule:
        return jsonify({"error": "Study schedule not found."}), 404
    if not check_ownership(schedule, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    data = request.get_json(silent=True) or {}
    days = schedule.get("days", [])
    found = False
    for day in days:
        if day.get("id") == task_id:
            if "completed" in data:
                day["completed"] = bool(data["completed"])
            else:
                day["completed"] = not bool(day.get("completed", False))
            found = True
            break

    if not found:
        return jsonify({"error": "Schedule task not found."}), 404

    updated = current_app.storage.update(
        "study_schedules",
        schedule_id,
        {"days": days, "updated_at": utc_now_iso()},
    )
    return jsonify({"schedule": updated}), 200
