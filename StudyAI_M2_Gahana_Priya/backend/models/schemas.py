"""
Data Schema Helpers for StudyAI
-------------------------------
Provides factory functions to create consistent, timestamped records
with unique IDs for both Firebase Firestore and Local JSON Storage.
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def generate_id(prefix: str = "") -> str:
    """Generate a clean unique identifier with an optional prefix."""
    raw = uuid.uuid4().hex[:12]
    return f"{prefix}_{raw}" if prefix else raw


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def new_user_record(name: str, email: str, password_hash: str) -> Dict[str, Any]:
    """Build a new user document (never stores plaintext passwords)."""
    return {
        "id": generate_id("usr"),
        "name": name.strip(),
        "email": email.strip().lower(),
        "password_hash": password_hash,
        "daily_study_hours": 2.0,
        "target_exam_date": "",
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }


def new_material_record(
    user_id: str,
    title: str,
    filename: str,
    file_type: str,
    file_size: int,
    extracted_text: str,
    storage_path: str = "",
    subject: str = "General",
) -> Dict[str, Any]:
    """Build a study material metadata + extracted text document."""
    word_count = len(extracted_text.split())
    return {
        "id": generate_id("mat"),
        "user_id": user_id,
        "title": title.strip(),
        "subject": subject.strip() or "General",
        "filename": filename,
        "file_type": file_type.lower(),
        "file_size": file_size,
        "word_count": word_count,
        "char_count": len(extracted_text),
        "extracted_text": extracted_text,
        "storage_path": storage_path,
        "created_at": utc_now_iso(),
    }


def new_summary_record(
    user_id: str,
    material_id: str,
    material_title: str,
    structured_summary: Dict[str, Any],
    model_used: str,
) -> Dict[str, Any]:
    """Build an AI-generated structured summary record."""
    return {
        "id": generate_id("sum"),
        "user_id": user_id,
        "material_id": material_id,
        "material_title": material_title,
        "topic_overview": structured_summary.get("topic_overview", ""),
        "important_concepts": structured_summary.get("important_concepts", []),
        "key_definitions": structured_summary.get("key_definitions", []),
        "main_principles": structured_summary.get("main_principles", []),
        "important_points": structured_summary.get("important_points", []),
        "short_revision_notes": structured_summary.get("short_revision_notes", []),
        "conclusion": structured_summary.get("conclusion", ""),
        "model_used": model_used,
        "created_at": utc_now_iso(),
    }


def new_flashcard_record(
    user_id: str,
    material_id: str,
    material_title: str,
    question: str,
    answer: str,
    topic: str = "General",
    difficulty: str = "Medium",
) -> Dict[str, Any]:
    """Build a single interactive flashcard record."""
    return {
        "id": generate_id("fc"),
        "user_id": user_id,
        "material_id": material_id,
        "material_title": material_title,
        "question": question.strip(),
        "answer": answer.strip(),
        "topic": topic.strip() or "General",
        "difficulty": difficulty.capitalize() if difficulty else "Medium",
        "status": "unreviewed",  # unreviewed | known | needs_revision
        "review_count": 0,
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }


def new_quiz_record(
    user_id: str,
    material_id: str,
    material_title: str,
    topic: str,
    difficulty: str,
    question_type: str,
    questions_with_answers: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Build a quiz record stored on the backend.
    IMPORTANT: `questions` includes `correct_answer` and `explanation`, which
    MUST be stripped before sending the quiz to the browser prior to submission.
    """
    return {
        "id": generate_id("quiz"),
        "user_id": user_id,
        "material_id": material_id,
        "material_title": material_title,
        "topic": topic.strip() or material_title,
        "difficulty": difficulty.capitalize(),
        "question_type": question_type,
        "question_count": len(questions_with_answers),
        "questions": questions_with_answers,
        "submitted": False,
        "created_at": utc_now_iso(),
    }


def sanitize_quiz_for_client(quiz: Dict[str, Any]) -> Dict[str, Any]:
    """Strip correct answers and explanations before sending an unsubmitted quiz."""
    safe_questions = []
    for q in quiz.get("questions", []):
        safe_q = {
            "id": q.get("id"),
            "question": q.get("question"),
            "type": q.get("type"),
            "topic": q.get("topic", quiz.get("topic", "General")),
        }
        if q.get("options") is not None:
            safe_q["options"] = q.get("options")
        safe_questions.append(safe_q)

    return {
        "id": quiz.get("id"),
        "material_id": quiz.get("material_id"),
        "material_title": quiz.get("material_title"),
        "topic": quiz.get("topic"),
        "difficulty": quiz.get("difficulty"),
        "question_type": quiz.get("question_type"),
        "question_count": quiz.get("question_count", len(safe_questions)),
        "questions": safe_questions,
        "submitted": quiz.get("submitted", False),
        "created_at": quiz.get("created_at"),
    }


def new_quiz_result_record(
    user_id: str,
    quiz_id: str,
    material_id: str,
    material_title: str,
    topic: str,
    difficulty: str,
    question_type: str,
    score: float,
    max_score: int,
    percentage: float,
    evaluated_questions: List[Dict[str, Any]],
    weak_topics: List[str],
    feedback: str,
) -> Dict[str, Any]:
    """Build a persisted quiz evaluation result record."""
    return {
        "id": generate_id("res"),
        "user_id": user_id,
        "quiz_id": quiz_id,
        "material_id": material_id,
        "material_title": material_title,
        "topic": topic,
        "difficulty": difficulty,
        "question_type": question_type,
        "score": round(score, 2),
        "max_score": max_score,
        "percentage": round(percentage, 1),
        "evaluated_questions": evaluated_questions,
        "weak_topics": weak_topics,
        "feedback": feedback,
        "created_at": utc_now_iso(),
    }


def new_schedule_record(
    user_id: str,
    days: List[Dict[str, Any]],
    daily_hours: float,
    exam_date: Optional[str],
    weak_topics: List[str],
    generation_mode: str,
) -> Dict[str, Any]:
    """Build a 7-day adaptive study schedule record."""
    return {
        "id": generate_id("sch"),
        "user_id": user_id,
        "days": days,
        "daily_hours": daily_hours,
        "exam_date": exam_date or "",
        "weak_topics": weak_topics,
        "generation_mode": generation_mode,
        "created_at": utc_now_iso(),
        "updated_at": utc_now_iso(),
    }
