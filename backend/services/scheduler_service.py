"""
Adaptive Study Scheduler & Analytics Service for StudyAI
------------------------------------------------------
Computes actual performance analytics and weak topics from stored records,
and generates 7-day personalized schedules using Groq AI with a deterministic
rule-based fallback scheduler when AI is unavailable.
"""

import logging
from collections import defaultdict
from typing import Any, Dict, List, Tuple

from services.groq_service import AIServiceError, GroqAIService
from services.storage_service import StorageService

logger = logging.getLogger(__name__)


def compute_user_analytics(storage: StorageService, user_id: str) -> Dict[str, Any]:
    """Calculate real-time analytics from all stored user collections."""
    materials = storage.list_by_field("materials", "user_id", user_id)
    summaries = storage.list_by_field("summaries", "user_id", user_id)
    flashcards = storage.list_by_field("flashcards", "user_id", user_id)
    quiz_results = storage.list_by_field("quiz_results", "user_id", user_id)
    schedules = storage.list_by_field("study_schedules", "user_id", user_id)

    # Quiz averages & topic-level breakdown
    total_quizzes = len(quiz_results)
    avg_score = (
        round(sum(r.get("percentage", 0) for r in quiz_results) / total_quizzes, 1)
        if total_quizzes > 0
        else 0.0
    )

    topic_scores: Dict[str, List[float]] = defaultdict(list)
    for res in quiz_results:
        for q in res.get("evaluated_questions", []):
            topic = q.get("topic") or res.get("topic") or "General"
            topic_scores[topic].append(100.0 if q.get("is_correct") else (q.get("score", 0.0) * 100.0))

    topic_averages: Dict[str, float] = {
        topic: round(sum(vals) / len(vals), 1) for topic, vals in topic_scores.items() if vals
    }

    # Weak topics: any topic averaging < 70%, sorted lowest first
    weak_topics_detailed: List[Dict[str, Any]] = []
    for topic, avg in sorted(topic_averages.items(), key=lambda x: x[1]):
        if avg < 70.0:
            weak_topics_detailed.append(
                {
                    "topic": topic,
                    "average_score": avg,
                    "attempts": len(topic_scores[topic]),
                    "severity": "High" if avg < 50.0 else "Medium",
                }
            )

    # Flashcard mastery breakdown
    fc_known = sum(1 for c in flashcards if c.get("status") == "known")
    fc_revision = sum(1 for c in flashcards if c.get("status") == "needs_revision")
    fc_unreviewed = len(flashcards) - fc_known - fc_revision

    # Latest schedule completion
    latest_schedule = schedules[0] if schedules else None
    schedule_total = len(latest_schedule.get("days", [])) if latest_schedule else 0
    schedule_completed = (
        sum(1 for d in latest_schedule.get("days", []) if d.get("completed"))
        if latest_schedule
        else 0
    )
    schedule_completion_pct = (
        round((schedule_completed / schedule_total) * 100, 1) if schedule_total > 0 else 0.0
    )

    # Overall learning progress index (weighted across active learning milestones)
    progress_components = []
    if materials:
        progress_components.append(min(100.0, len(materials) * 20.0))
    if summaries:
        progress_components.append(min(100.0, len(summaries) * 25.0))
    if flashcards:
        progress_components.append((fc_known / len(flashcards)) * 100.0)
    if quiz_results:
        progress_components.append(avg_score)
    if schedule_total:
        progress_components.append(schedule_completion_pct)

    learning_progress = (
        round(sum(progress_components) / len(progress_components), 1)
        if progress_components
        else 0.0
    )

    # Recent quiz history sorted chronologically for charts (oldest -> newest)
    chronological_results = sorted(
        quiz_results, key=lambda r: r.get("created_at", "")
    )
    performance_trend = [
        {
            "quiz_id": r.get("quiz_id"),
            "label": (r.get("topic") or r.get("material_title") or "Quiz")[:22],
            "percentage": r.get("percentage", 0),
            "difficulty": r.get("difficulty", "Medium"),
            "created_at": r.get("created_at"),
        }
        for r in chronological_results[-12:]
    ]

    return {
        "overview": {
            "total_materials": len(materials),
            "total_summaries": len(summaries),
            "total_flashcards": len(flashcards),
            "flashcards_known": fc_known,
            "flashcards_needs_revision": fc_revision,
            "flashcards_unreviewed": fc_unreviewed,
            "total_quizzes": total_quizzes,
            "average_quiz_score": avg_score,
            "learning_progress": learning_progress,
            "schedule_completed_days": schedule_completed,
            "schedule_total_days": schedule_total,
            "schedule_completion_pct": schedule_completion_pct,
        },
        "topic_averages": topic_averages,
        "weak_topics": weak_topics_detailed,
        "performance_trend": performance_trend,
        "recent_materials": [
            {
                "id": m["id"],
                "title": m["title"],
                "subject": m.get("subject", "General"),
                "file_type": m.get("file_type", "txt"),
                "word_count": m.get("word_count", 0),
                "created_at": m.get("created_at"),
            }
            for m in materials[:5]
        ],
        "recent_quizzes": [
            {
                "quiz_id": r.get("quiz_id"),
                "material_title": r.get("material_title"),
                "topic": r.get("topic"),
                "score": r.get("score"),
                "max_score": r.get("max_score"),
                "percentage": r.get("percentage"),
                "created_at": r.get("created_at"),
            }
            for r in quiz_results[:5]
        ],
    }


def generate_adaptive_schedule(
    ai_service: GroqAIService,
    materials: List[Dict[str, Any]],
    analytics: Dict[str, Any],
    daily_hours: float = 2.0,
    exam_date: str = "",
    custom_topics: List[str] = None,
) -> Tuple[List[Dict[str, Any]], List[str], str]:
    """
    Create a 7-day study schedule using Groq AI, automatically falling back
    to the rule-based scheduler if Groq is unconfigured or fails.

    Returns:
        (days, weak_topics_list, generation_mode)
    """
    topic_averages: Dict[str, float] = analytics.get("topic_averages", {})
    weak_topics = [w["topic"] for w in analytics.get("weak_topics", [])]

    available_topics: List[str] = []
    if custom_topics:
        available_topics.extend([t.strip() for t in custom_topics if t.strip()])
    for m in materials:
        label = m.get("title") or m.get("subject")
        if label and label not in available_topics:
            available_topics.append(label)
    for t in topic_averages.keys():
        if t not in available_topics:
            available_topics.append(t)

    if not available_topics:
        available_topics = ["Core Study Concepts", "Practice & Active Recall"]

    if ai_service.is_configured:
        try:
            days = ai_service.generate_study_schedule(
                topics=available_topics,
                weak_topics=weak_topics,
                quiz_performance=topic_averages,
                daily_hours=daily_hours,
                exam_date=exam_date,
            )
            return days, weak_topics, "groq_ai"
        except AIServiceError as exc:
            logger.warning(
                "Groq schedule generation failed (%s). Using rule-based fallback scheduler.",
                exc.message,
            )

    days = build_rule_based_schedule(
        available_topics=available_topics,
        weak_topics=weak_topics,
        topic_averages=topic_averages,
        daily_hours=daily_hours,
        exam_date=exam_date,
    )
    return days, weak_topics, "rule_based_fallback"


def build_rule_based_schedule(
    available_topics: List[str],
    weak_topics: List[str],
    topic_averages: Dict[str, float],
    daily_hours: float = 2.0,
    exam_date: str = "",
) -> List[Dict[str, Any]]:
    """
    Deterministic 7-day scheduler that prioritizes weak topics and low-scoring
    subjects, distributing focused study and active-recall revision tasks.
    """
    total_minutes = max(30, min(int(daily_hours * 60), 480))

    # Order topics: weak topics first (lowest score first), then remaining topics
    ordered_topics: List[Tuple[str, str]] = []
    seen = set()

    for wt in weak_topics:
        if wt not in seen:
            ordered_topics.append((wt, "High"))
            seen.add(wt)

    for topic in available_topics:
        if topic not in seen:
            score = topic_averages.get(topic)
            priority = "High" if (score is not None and score < 70) else "Medium"
            ordered_topics.append((topic, priority))
            seen.add(topic)

    if not ordered_topics:
        ordered_topics = [("Foundational Concepts", "Medium")]

    activities = [
        "Read structured AI summary and annotate key definitions",
        "Deep-dive concept mapping and worked examples",
        "Active recall drill using flashcards and self-explanation",
        "Timed practice quiz and mistake analysis",
        "Consolidate weak sub-topics and rewrite short notes",
        "Mixed-topic problem solving and spaced repetition",
        "Full weekly review and mock assessment",
    ]
    revisions = [
        "Review 10 flashcards marked 'Needs Revision'",
        "Write a 5-bullet recall sheet without looking at notes",
        "Retake a 5-question MCQ quiz on today's topic",
        "Review incorrect quiz explanations from previous attempts",
        "Teach key principles aloud in plain language",
        "Quick 15-minute flashcard shuffle sprint",
        "Final checkpoint quiz across all covered topics",
    ]

    days: List[Dict[str, Any]] = []
    for day_num in range(1, 8):
        if day_num == 7:
            topic_name = weak_topics[0] if weak_topics else ordered_topics[0][0]
            priority = "High" if weak_topics else "Low"
            topic_label = f"Comprehensive Review: {topic_name}"
        else:
            topic_name, priority = ordered_topics[(day_num - 1) % len(ordered_topics)]
            topic_label = topic_name

        # Slightly boost time on High priority days if exam_date is set
        duration = total_minutes
        if exam_date and priority == "High":
            duration = min(480, int(total_minutes * 1.1))

        days.append(
            {
                "id": f"day_{day_num}",
                "day": day_num,
                "day_label": f"Day {day_num}",
                "topic": topic_label,
                "duration_minutes": duration,
                "priority": priority,
                "learning_activity": activities[day_num - 1],
                "revision_task": revisions[day_num - 1],
                "completed": False,
            }
        )

    return days
