"""
Groq AI Service for StudyAI
---------------------------
Provides modular, reusable functions for educational content generation
and answer evaluation using the Groq API (`llama-3.3-70b-versatile` or
any model configured via `GROQ_MODEL`).

Handles:
- Missing API keys
- Token limitations (safe context truncation)
- Malformed or fenced JSON responses
- API rate limits and network errors
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

from groq import Groq, APIConnectionError, APIError, RateLimitError

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Base exception for AI service failures."""

    def __init__(self, message: str, code: str = "AI_ERROR", status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


class AINotConfiguredError(AIServiceError):
    """Raised when GROQ_API_KEY is missing."""

    def __init__(self):
        super().__init__(
            message=(
                "GROQ_API_KEY is not configured. Add your Groq API key to `.env` "
                "to enable AI summaries, flashcards, and quiz generation."
            ),
            code="AI_NOT_CONFIGURED",
            status_code=503,
        )


class GroqAIService:
    """Wrapper around Groq Python SDK with strict JSON validation."""

    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.3-70b-versatile",
        max_input_chars: int = 18000,
    ):
        self.api_key = (api_key or "").strip()
        self.model = (model or "llama-3.3-70b-versatile").strip()
        self.max_input_chars = max_input_chars
        self.client: Optional[Groq] = Groq(api_key=self.api_key) if self.api_key else None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.client is not None)

    def _prepare_context(self, text: str) -> str:
        """Trim overly long study material to stay within model token limits."""
        cleaned = (text or "").strip()
        if len(cleaned) <= self.max_input_chars:
            return cleaned
        cutoff = cleaned[: self.max_input_chars]
        last_period = cutoff.rfind(".")
        if last_period > int(self.max_input_chars * 0.7):
            cutoff = cutoff[: last_period + 1]
        return cutoff + "\n\n[Note: Material truncated to fit model context window.]"

    def _chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 2400,
    ) -> Any:
        """Send a chat completion request and parse the JSON response safely."""
        if not self.is_configured:
            raise AINotConfiguredError()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            raw_content = response.choices[0].message.content if response.choices else ""
        except RateLimitError as exc:
            logger.warning("Groq API rate limit hit: %s", exc)
            raise AIServiceError(
                "Groq AI rate limit reached. Please wait a moment and try again.",
                code="AI_RATE_LIMIT",
                status_code=429,
            ) from exc
        except APIConnectionError as exc:
            logger.error("Groq API network connection error: %s", exc)
            raise AIServiceError(
                "Could not reach Groq AI servers. Check your internet connection.",
                code="AI_NETWORK_ERROR",
                status_code=503,
            ) from exc
        except APIError as exc:
            logger.error("Groq API error: %s", exc)
            raise AIServiceError(
                f"Groq AI returned an error: {getattr(exc, 'message', str(exc))}",
                code="AI_API_ERROR",
                status_code=502,
            ) from exc
        except Exception as exc:
            logger.exception("Unexpected Groq request error")
            raise AIServiceError(
                f"Unexpected error calling Groq AI: {exc}",
                code="AI_UNEXPECTED_ERROR",
                status_code=502,
            ) from exc

        return self._parse_json_response(raw_content)

    @staticmethod
    def _parse_json_response(raw_text: str) -> Any:
        """Extract and parse JSON from an LLM response, stripping markdown fences."""
        if not raw_text or not raw_text.strip():
            raise AIServiceError(
                "AI returned an empty response.", code="AI_EMPTY_RESPONSE", status_code=502
            )

        text = raw_text.strip()
        # Strip ```json ... ``` or ``` ... ``` fences
        fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if fence_match:
            text = fence_match.group(1).strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try finding the outermost JSON object or array
            obj_match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", text)
            if obj_match:
                try:
                    return json.loads(obj_match.group(1))
                except json.JSONDecodeError as exc:
                    raise AIServiceError(
                        "AI returned malformed JSON that could not be parsed.",
                        code="AI_INVALID_JSON",
                        status_code=502,
                    ) from exc
            raise AIServiceError(
                "AI response did not contain valid JSON.",
                code="AI_INVALID_JSON",
                status_code=502,
            )

    # ------------------------------------------------------------------
    # 1. Summary Generation
    # ------------------------------------------------------------------
    def generate_summary(self, material_text: str, title: str) -> Dict[str, Any]:
        """Generate a 7-part structured educational summary strictly from material_text."""
        context = self._prepare_context(material_text)
        system_prompt = (
            "You are an expert academic tutor. Produce a structured, accurate study summary "
            "based ONLY on the provided study material. Do not invent facts outside the text. "
            "Respond strictly with valid JSON matching the requested schema."
        )
        user_prompt = f"""Analyze the following study material titled "{title}" and return ONLY a JSON object with these exact keys:
{{
  "topic_overview": "2-4 sentence clear overview of the material",
  "important_concepts": ["concept 1", "concept 2", ...],
  "key_definitions": [{{"term": "Term", "definition": "Clear definition from material"}}],
  "main_principles": ["principle 1", "principle 2", ...],
  "important_points": ["bullet point 1", "bullet point 2", ...],
  "short_revision_notes": ["quick memory note 1", "quick memory note 2", ...],
  "conclusion": "Concise wrap-up paragraph"
}}

Study Material:
\"\"\"
{context}
\"\"\""""
        data = self._chat_json(system_prompt, user_prompt, temperature=0.25, max_tokens=2600)
        if not isinstance(data, dict):
            raise AIServiceError("Summary response was not a JSON object.", code="AI_INVALID_SCHEMA")

        return {
            "topic_overview": str(data.get("topic_overview", "")).strip(),
            "important_concepts": _ensure_str_list(data.get("important_concepts")),
            "key_definitions": _ensure_definitions(data.get("key_definitions")),
            "main_principles": _ensure_str_list(data.get("main_principles")),
            "important_points": _ensure_str_list(data.get("important_points")),
            "short_revision_notes": _ensure_str_list(data.get("short_revision_notes")),
            "conclusion": str(data.get("conclusion", "")).strip(),
        }

    # ------------------------------------------------------------------
    # 2. Flashcard Generation
    # ------------------------------------------------------------------
    def generate_flashcards(
        self, material_text: str, title: str, count: int = 8, topic: str = ""
    ) -> List[Dict[str, str]]:
        """Generate Q&A flashcards with topic and difficulty level."""
        context = self._prepare_context(material_text)
        count = max(3, min(int(count), 20))
        topic_focus = f' focusing on the topic "{topic}"' if topic else ""

        system_prompt = (
            "You are an expert educator creating high-retention study flashcards strictly "
            "from the provided study material. Respond strictly with valid JSON."
        )
        user_prompt = f"""Create {count} study flashcards from "{title}"{topic_focus}.
Return ONLY a JSON object with a "flashcards" array:
{{
  "flashcards": [
    {{
      "question": "Clear, focused question",
      "answer": "Concise, accurate answer based on the text",
      "topic": "Specific sub-topic name",
      "difficulty": "Easy | Medium | Hard"
    }}
  ]
}}

Study Material:
\"\"\"
{context}
\"\"\""""
        data = self._chat_json(system_prompt, user_prompt, temperature=0.3, max_tokens=2200)
        items = data.get("flashcards") if isinstance(data, dict) else data
        if not isinstance(items, list) or not items:
            raise AIServiceError("AI failed to return a valid flashcards list.", code="AI_INVALID_SCHEMA")

        cards: List[Dict[str, str]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            q = str(item.get("question", "")).strip()
            a = str(item.get("answer", "")).strip()
            if not q or not a:
                continue
            diff = str(item.get("difficulty", "Medium")).strip().capitalize()
            if diff not in {"Easy", "Medium", "Hard"}:
                diff = "Medium"
            cards.append(
                {
                    "question": q,
                    "answer": a,
                    "topic": str(item.get("topic", topic or title)).strip() or "General",
                    "difficulty": diff,
                }
            )

        if not cards:
            raise AIServiceError("No valid flashcards were parsed from AI output.", code="AI_INVALID_SCHEMA")
        return cards

    # ------------------------------------------------------------------
    # 3. MCQ Generation
    # ------------------------------------------------------------------
    def generate_mcq_questions(
        self,
        material_text: str,
        count: int = 5,
        difficulty: str = "Medium",
        topic: str = "",
    ) -> List[Dict[str, Any]]:
        """Generate multiple-choice questions with 4 options, answer, and explanation."""
        context = self._prepare_context(material_text)
        count = max(1, min(int(count), 15))
        topic_hint = f' focused on "{topic}"' if topic else ""

        system_prompt = (
            "You are an assessment designer generating fair, unambiguous multiple-choice questions "
            "strictly grounded in the provided study material. Respond ONLY with valid JSON."
        )
        user_prompt = f"""Generate {count} {difficulty}-level multiple-choice questions{topic_hint}.
Return ONLY a JSON object:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Exact text of the correct option from options array",
      "explanation": "Brief explanation referencing the study material",
      "topic": "Specific topic name"
    }}
  ]
}}

Study Material:
\"\"\"
{context}
\"\"\""""
        data = self._chat_json(system_prompt, user_prompt, temperature=0.3, max_tokens=2600)
        return _normalize_quiz_questions(data, expected_type="mcq", fallback_topic=topic or "General")

    # ------------------------------------------------------------------
    # 4. True / False Generation
    # ------------------------------------------------------------------
    def generate_true_false_questions(
        self,
        material_text: str,
        count: int = 5,
        difficulty: str = "Medium",
        topic: str = "",
    ) -> List[Dict[str, Any]]:
        """Generate True/False questions strictly from study material."""
        context = self._prepare_context(material_text)
        count = max(1, min(int(count), 15))
        topic_hint = f' focused on "{topic}"' if topic else ""

        system_prompt = (
            "You are an assessment designer generating clear True/False statements "
            "strictly from the provided study material. Respond ONLY with valid JSON."
        )
        user_prompt = f"""Generate {count} {difficulty}-level True/False questions{topic_hint}.
Return ONLY a JSON object:
{{
  "questions": [
    {{
      "question": "Clear declarative statement to evaluate as True or False.",
      "options": ["True", "False"],
      "correct_answer": "True or False",
      "explanation": "Why the statement is true or false based on the material",
      "topic": "Specific topic name"
    }}
  ]
}}

Study Material:
\"\"\"
{context}
\"\"\""""
        data = self._chat_json(system_prompt, user_prompt, temperature=0.25, max_tokens=2000)
        return _normalize_quiz_questions(
            data, expected_type="true_false", fallback_topic=topic or "General"
        )

    # ------------------------------------------------------------------
    # 5. Short Answer Generation
    # ------------------------------------------------------------------
    def generate_short_answer_questions(
        self,
        material_text: str,
        count: int = 5,
        difficulty: str = "Medium",
        topic: str = "",
    ) -> List[Dict[str, Any]]:
        """Generate short-answer questions with reference answers."""
        context = self._prepare_context(material_text)
        count = max(1, min(int(count), 10))
        topic_hint = f' focused on "{topic}"' if topic else ""

        system_prompt = (
            "You are an assessment designer generating concise short-answer questions "
            "strictly from the provided study material. Respond ONLY with valid JSON."
        )
        user_prompt = f"""Generate {count} {difficulty}-level short-answer questions{topic_hint}.
Return ONLY a JSON object:
{{
  "questions": [
    {{
      "question": "Short-answer question requiring 1-3 sentences",
      "correct_answer": "Ideal concise reference answer",
      "explanation": "Key points a complete answer must include",
      "topic": "Specific topic name"
    }}
  ]
}}

Study Material:
\"\"\"
{context}
\"\"\""""
        data = self._chat_json(system_prompt, user_prompt, temperature=0.3, max_tokens=2200)
        return _normalize_quiz_questions(
            data, expected_type="short_answer", fallback_topic=topic or "General"
        )

    # ------------------------------------------------------------------
    # 6. Short Answer Evaluation
    # ------------------------------------------------------------------
    def evaluate_short_answer(
        self,
        question: str,
        expected_answer: str,
        user_answer: str,
        context_text: str = "",
    ) -> Dict[str, Any]:
        """
        Evaluate a student's short answer using Groq AI, with safe deterministic
        fallback if the AI service is unconfigured or fails.
        """
        cleaned_user = (user_answer or "").strip()
        if not cleaned_user:
            return {
                "is_correct": False,
                "score": 0.0,
                "feedback": "No answer was submitted.",
                "uncertain": False,
                "evaluated_by": "validation",
            }

        if not self.is_configured:
            return _fallback_evaluate_short_answer(expected_answer, cleaned_user)

        snippet = self._prepare_context(context_text)[:4000] if context_text else ""
        system_prompt = (
            "You are a fair academic grader evaluating a student's short-answer response. "
            "Compare meaning rather than exact wording. If the answer is partially right or ambiguous, "
            "mark uncertain=true and award partial credit (0.0 to 1.0). Respond strictly with valid JSON."
        )
        user_prompt = f"""Grade this student response and return ONLY JSON:
{{
  "is_correct": true or false (true if score >= 0.6),
  "score": number between 0.0 and 1.0,
  "feedback": "Constructive 1-2 sentence feedback explaining what was right or missing",
  "uncertain": true or false
}}

Question: {question}
Reference Answer: {expected_answer}
Student Answer: {cleaned_user}
Reference Context: {snippet}"""

        try:
            data = self._chat_json(system_prompt, user_prompt, temperature=0.1, max_tokens=400)
            if isinstance(data, dict):
                score = float(data.get("score", 0.0))
                score = max(0.0, min(1.0, score))
                uncertain = bool(data.get("uncertain", False))
                is_correct = bool(data.get("is_correct", score >= 0.6))
                feedback = str(data.get("feedback", "")).strip() or (
                    "Answer evaluated against reference criteria."
                )
                if uncertain and "review" not in feedback.lower():
                    feedback += " (Marked for manual review due to partial or ambiguous phrasing.)"
                return {
                    "is_correct": is_correct,
                    "score": round(score, 2),
                    "feedback": feedback,
                    "uncertain": uncertain,
                    "evaluated_by": "groq_ai",
                }
        except AIServiceError as exc:
            logger.warning("Short-answer AI evaluation failed (%s); using safe fallback.", exc.message)
        except Exception as exc:
            logger.warning("Unexpected short-answer evaluation failure (%s); using safe fallback.", exc)

        return _fallback_evaluate_short_answer(expected_answer, cleaned_user)

    # ------------------------------------------------------------------
    # 7. Study Schedule Generation
    # ------------------------------------------------------------------
    def generate_study_schedule(
        self,
        topics: List[str],
        weak_topics: List[str],
        quiz_performance: Dict[str, float],
        daily_hours: float,
        exam_date: str = "",
    ) -> List[Dict[str, Any]]:
        """Generate a personalized 7-day study schedule prioritizing weak topics."""
        system_prompt = (
            "You are an adaptive academic study coach. Create a realistic 7-day study plan "
            "prioritizing weak topics and lower-scoring subjects. Respond strictly with valid JSON."
        )
        user_prompt = f"""Create a 7-day personalized study plan and return ONLY a JSON object:
{{
  "days": [
    {{
      "day": 1,
      "day_label": "Day 1",
      "topic": "Topic name",
      "duration_minutes": 90,
      "priority": "High | Medium | Low",
      "learning_activity": "Focused active study task",
      "revision_task": "Practice quiz or flashcard review task"
    }}
  ]
}}

Student Profile:
- Available Topics: {json.dumps(topics)}
- Weak Topics (Highest Priority): {json.dumps(weak_topics)}
- Average Score by Topic (%): {json.dumps(quiz_performance)}
- Daily Available Study Time: {daily_hours} hours ({int(daily_hours * 60)} minutes)
- Target Exam Date: {exam_date or "Not specified"}

Ensure exactly 7 days (day 1 through day 7)."""

        data = self._chat_json(system_prompt, user_prompt, temperature=0.35, max_tokens=2400)
        days = data.get("days") if isinstance(data, dict) else data
        if not isinstance(days, list) or len(days) < 7:
            raise AIServiceError("AI did not return a complete 7-day schedule.", code="AI_INVALID_SCHEMA")

        normalized_days: List[Dict[str, Any]] = []
        default_minutes = max(30, int(daily_hours * 60))
        for idx, item in enumerate(days[:7], start=1):
            if not isinstance(item, dict):
                continue
            priority = str(item.get("priority", "Medium")).strip().capitalize()
            if priority not in {"High", "Medium", "Low"}:
                priority = "Medium"
            try:
                duration = int(item.get("duration_minutes", default_minutes))
            except (TypeError, ValueError):
                duration = default_minutes
            normalized_days.append(
                {
                    "id": f"day_{idx}",
                    "day": idx,
                    "day_label": str(item.get("day_label", f"Day {idx}")).strip(),
                    "topic": str(item.get("topic", topics[0] if topics else "Core Review")).strip(),
                    "duration_minutes": max(15, min(duration, 480)),
                    "priority": priority,
                    "learning_activity": str(
                        item.get("learning_activity", "Review core concepts and notes")
                    ).strip(),
                    "revision_task": str(
                        item.get("revision_task", "Complete practice flashcards and self-quiz")
                    ).strip(),
                    "completed": False,
                }
            )

        if len(normalized_days) < 7:
            raise AIServiceError("AI returned fewer than 7 valid schedule days.", code="AI_INVALID_SCHEMA")
        return normalized_days


# ----------------------------------------------------------------------
# Helper normalizers & safe deterministic fallback evaluator
# ----------------------------------------------------------------------

def _ensure_str_list(val: Any) -> List[str]:
    if not isinstance(val, list):
        return []
    return [str(item).strip() for item in val if str(item).strip()]


def _ensure_definitions(val: Any) -> List[Dict[str, str]]:
    if not isinstance(val, list):
        return []
    out = []
    for item in val:
        if isinstance(item, dict):
            term = str(item.get("term", "")).strip()
            definition = str(item.get("definition", "")).strip()
            if term and definition:
                out.append({"term": term, "definition": definition})
        elif isinstance(item, str) and ":" in item:
            term, definition = item.split(":", 1)
            out.append({"term": term.strip(), "definition": definition.strip()})
    return out


def _normalize_quiz_questions(
    data: Any, expected_type: str, fallback_topic: str
) -> List[Dict[str, Any]]:
    raw_items = data.get("questions") if isinstance(data, dict) else data
    if not isinstance(raw_items, list) or not raw_items:
        raise AIServiceError("AI did not return a valid list of questions.", code="AI_INVALID_SCHEMA")

    normalized: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            continue
        question_text = str(item.get("question", "")).strip()
        correct_answer = str(item.get("correct_answer", "")).strip()
        explanation = str(item.get("explanation", "")).strip()
        topic = str(item.get("topic", fallback_topic)).strip() or fallback_topic
        if not question_text or not correct_answer:
            continue

        entry: Dict[str, Any] = {
            "id": f"q_{idx}",
            "question": question_text,
            "type": expected_type,
            "topic": topic,
            "correct_answer": correct_answer,
            "explanation": explanation or "Refer to your study material for details.",
        }

        if expected_type == "mcq":
            options = _ensure_str_list(item.get("options"))
            if len(options) < 2:
                continue
            if correct_answer not in options:
                # Match case-insensitively or replace/append cleanly
                matched = next(
                    (opt for opt in options if opt.lower() == correct_answer.lower()), None
                )
                if matched:
                    entry["correct_answer"] = matched
                else:
                    options[0] = correct_answer
            entry["options"] = options[:4]
        elif expected_type == "true_false":
            entry["options"] = ["True", "False"]
            entry["correct_answer"] = (
                "True" if correct_answer.lower().startswith("t") else "False"
            )

        normalized.append(entry)

    if not normalized:
        raise AIServiceError(
            "No valid questions could be parsed from AI output.", code="AI_INVALID_SCHEMA"
        )
    return normalized


def _fallback_evaluate_short_answer(
    expected_answer: str, user_answer: str
) -> Dict[str, Any]:
    """
    Transparent heuristic fallback when Groq AI is unavailable or unconfigured.
    Compares meaningful keyword overlap and flags borderline scores as uncertain.
    """
    stop_words = {
        "the", "a", "an", "is", "are", "was", "were", "in", "on", "at", "to",
        "of", "and", "or", "for", "with", "that", "this", "it", "as", "by", "be",
    }

    def tokenize(text: str) -> set:
        words = re.findall(r"[a-zA-Z0-9]+", text.lower())
        return {w for w in words if len(w) > 2 and w not in stop_words}

    expected_tokens = tokenize(expected_answer)
    user_tokens = tokenize(user_answer)

    if not expected_tokens:
        overlap = 0.5
    else:
        overlap = len(expected_tokens & user_tokens) / len(expected_tokens)

    is_correct = overlap >= 0.55
    uncertain = 0.25 <= overlap < 0.75
    feedback = (
        f"Evaluated via offline keyword matching (overlap: {int(overlap * 100)}%). "
        f"Compare with the reference answer: {expected_answer}"
    )
    if uncertain:
        feedback += " Marked as uncertain — review manually or configure Groq AI for semantic grading."

    return {
        "is_correct": is_correct,
        "score": round(min(1.0, overlap), 2),
        "feedback": feedback,
        "uncertain": uncertain,
        "evaluated_by": "fallback_heuristic",
    }
