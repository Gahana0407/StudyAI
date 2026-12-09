"""
AI Quiz Generation & Server-Side Evaluation Routes
--------------------------------------------------
SECURITY: Correct answers and explanations are stored ONLY on the backend
until the quiz is submitted. Unsubmitted quizzes returned to the browser
are stripped via `sanitize_quiz_for_client`.
"""

from collections import defaultdict
from flask import Blueprint, current_app, g, jsonify, request
from models.schemas import (
    new_quiz_record,
    new_quiz_result_record,
    sanitize_quiz_for_client,
)
from services.groq_service import AIServiceError
from utils.auth import check_ownership, require_auth

quizzes_bp = Blueprint("quizzes", __name__, url_prefix="/api/quizzes")

VALID_QUESTION_TYPES = {"mcq", "true_false", "short_answer"}
VALID_DIFFICULTIES = {"easy", "medium", "hard"}


@quizzes_bp.post("/generate")
@require_auth
def generate_quiz():
    data = request.get_json(silent=True) or {}
    material_id = (data.get("material_id") or "").strip()
    question_type = (data.get("question_type") or "mcq").strip().lower()
    difficulty = (data.get("difficulty") or "medium").strip().lower()
    topic = (data.get("topic") or "").strip()

    try:
        num_questions = int(data.get("num_questions", 5))
    except (TypeError, ValueError):
        num_questions = 5
    num_questions = max(1, min(num_questions, 15))

    if not material_id:
        return jsonify({"error": "material_id is required.", "code": "VALIDATION_ERROR"}), 400
    if question_type not in VALID_QUESTION_TYPES:
        return (
            jsonify(
                {
                    "error": "question_type must be 'mcq', 'true_false', or 'short_answer'.",
                    "code": "VALIDATION_ERROR",
                }
            ),
            400,
        )
    if difficulty not in VALID_DIFFICULTIES:
        difficulty = "medium"

    material = current_app.storage.get("materials", material_id)
    if not material:
        return jsonify({"error": "Study material not found."}), 404
    if not check_ownership(material, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    text = material.get("extracted_text", "")
    ai = current_app.ai_service
    effective_topic = topic or material.get("title", "General")

    try:
        if question_type == "mcq":
            questions = ai.generate_mcq_questions(text, num_questions, difficulty.capitalize(), topic)
        elif question_type == "true_false":
            questions = ai.generate_true_false_questions(
                text, num_questions, difficulty.capitalize(), topic
            )
        else:
            questions = ai.generate_short_answer_questions(
                text, num_questions, difficulty.capitalize(), topic
            )
    except AIServiceError as exc:
        return jsonify({"error": exc.message, "code": exc.code}), exc.status_code

    quiz_record = new_quiz_record(
        user_id=g.user_id,
        material_id=material_id,
        material_title=material.get("title", "Study Material"),
        topic=effective_topic,
        difficulty=difficulty,
        question_type=question_type,
        questions_with_answers=questions,
    )
    current_app.storage.insert("quizzes", quiz_record["id"], quiz_record)

    return jsonify({"quiz": sanitize_quiz_for_client(quiz_record)}), 201


@quizzes_bp.get("/<quiz_id>")
@require_auth
def get_quiz(quiz_id: str):
    """Fetch quiz questions without exposing the backend answer key."""
    quiz = current_app.storage.get("quizzes", quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found."}), 404
    if not check_ownership(quiz, g.user_id):
        return jsonify({"error": "Access denied."}), 403
    return jsonify({"quiz": sanitize_quiz_for_client(quiz)}), 200


@quizzes_bp.post("/<quiz_id>/submit")
@require_auth
def submit_quiz(quiz_id: str):
    """Evaluate quiz answers strictly on the server and save the result."""
    quiz = current_app.storage.get("quizzes", quiz_id)
    if not quiz:
        return jsonify({"error": "Quiz not found."}), 404
    if not check_ownership(quiz, g.user_id):
        return jsonify({"error": "Access denied."}), 403
    if quiz.get("submitted"):
        return (
            jsonify(
                {
                    "error": "This quiz has already been submitted.",
                    "quiz_id": quiz_id,
                }
            ),
            409,
        )

    payload = request.get_json(silent=True) or {}
    submitted_answers = payload.get("answers")
    if not isinstance(submitted_answers, dict):
        return jsonify({"error": "answers dictionary is required.", "code": "VALIDATION_ERROR"}), 400

    material = current_app.storage.get("materials", quiz.get("material_id", ""))
    material_text = material.get("extracted_text", "") if material else ""

    evaluated = []
    total_score = 0.0
    topic_breakdown = defaultdict(list)

    for q in quiz.get("questions", []):
        qid = q.get("id")
        user_ans = str(submitted_answers.get(qid, "")).strip()
        correct_ans = str(q.get("correct_answer", "")).strip()
        q_type = q.get("type", "mcq")
        q_topic = q.get("topic") or quiz.get("topic") or "General"

        if q_type == "short_answer":
            eval_res = current_app.ai_service.evaluate_short_answer(
                question=q.get("question", ""),
                expected_answer=correct_ans,
                user_answer=user_ans,
                context_text=material_text,
            )
            q_score = float(eval_res["score"])
            is_correct = bool(eval_res["is_correct"])
            eval_feedback = eval_res["feedback"]
            uncertain = bool(eval_res.get("uncertain", False))
            evaluated_by = eval_res.get("evaluated_by", "groq_ai")
        else:
            is_correct = user_ans.lower() == correct_ans.lower()
            q_score = 1.0 if is_correct else 0.0
            eval_feedback = (
                "Correct!"
                if is_correct
                else f"Incorrect. The correct answer is '{correct_ans}'."
            )
            uncertain = False
            evaluated_by = "exact_match"

        total_score += q_score
        topic_breakdown[q_topic].append(q_score)

        evaluated.append(
            {
                "id": qid,
                "question": q.get("question"),
                "type": q_type,
                "topic": q_topic,
                "options": q.get("options"),
                "user_answer": user_ans,
                "correct_answer": correct_ans,
                "explanation": q.get("explanation", ""),
                "is_correct": is_correct,
                "score": round(q_score, 2),
                "feedback": eval_feedback,
                "uncertain": uncertain,
                "evaluated_by": evaluated_by,
            }
        )

    max_score = len(quiz.get("questions", []))
    percentage = (total_score / max_score) * 100.0 if max_score > 0 else 0.0

    weak_topics = [
        t for t, scores in topic_breakdown.items() if (sum(scores) / len(scores)) < 0.7
    ]

    if percentage >= 85:
        overall_feedback = "Excellent mastery! Continue with spaced revision to keep these concepts sharp."
    elif percentage >= 70:
        overall_feedback = "Good progress! Review the missed explanations and reinforce any tricky concepts."
    elif percentage >= 50:
        overall_feedback = (
            "Moderate understanding. Focus on the flagged weak topics using flashcards and your AI summary."
        )
    else:
        overall_feedback = (
            "Needs focused revision. Revisit the material summary and generate a new adaptive study plan."
        )

    result_record = new_quiz_result_record(
        user_id=g.user_id,
        quiz_id=quiz_id,
        material_id=quiz.get("material_id", ""),
        material_title=quiz.get("material_title", "Study Material"),
        topic=quiz.get("topic", "General"),
        difficulty=quiz.get("difficulty", "Medium"),
        question_type=quiz.get("question_type", "mcq"),
        score=total_score,
        max_score=max_score,
        percentage=percentage,
        evaluated_questions=evaluated,
        weak_topics=weak_topics,
        feedback=overall_feedback,
    )

    current_app.storage.insert("quiz_results", result_record["id"], result_record)
    current_app.storage.update("quizzes", quiz_id, {"submitted": True})

    return jsonify({"result": result_record}), 200


@quizzes_bp.get("/history")
@require_auth
def quiz_history():
    results = current_app.storage.list_by_field("quiz_results", "user_id", g.user_id)
    return jsonify({"history": results}), 200


@quizzes_bp.get("/<quiz_id>/results")
@require_auth
def get_quiz_results(quiz_id: str):
    results = current_app.storage.list_by_field("quiz_results", "quiz_id", quiz_id)
    user_results = [r for r in results if check_ownership(r, g.user_id)]
    if not user_results:
        return jsonify({"error": "Quiz results not found."}), 404
    return jsonify({"result": user_results[0]}), 200
