# StudyAI — REST API Documentation

**Base URL:** `http://localhost:5000/api`  
All protected endpoints require the HTTP header:
```http
Authorization: Bearer <token>
```

---

## 1. General
### `GET /api/health`
Returns backend health, Groq AI configuration status, active model, and storage mode (`firebase` or `local_json`).
- **Auth required:** No
- **Response (`200 OK`):**
```json
{
  "status": "ok",
  "service": "StudyAI Backend API",
  "timestamp": "2026-12-07T13:30:00+00:00",
  "ai_configured": false,
  "ai_model": "llama-3.3-70b-versatile",
  "storage": {
    "mode": "local_json",
    "firebase_configured": false,
    "fallback_active": true,
    "firebase_error": null
  }
}
```

---

## 2. Authentication & Profile
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register a student (`name`, `email`, `password`) | No |
| `POST` | `/api/auth/login` | Login (`email`, `password`) -> returns `user` + `token` | No |
| `POST` | `/api/auth/logout` | Sign out current session | Yes |
| `GET` | `/api/auth/me` | Get authenticated user profile | Yes |
| `PUT` | `/api/auth/profile` | Update `name`, `daily_study_hours`, `target_exam_date` | Yes |

---

## 3. Study Materials
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/materials/upload` | Upload PDF/DOCX/TXT (`multipart/form-data` with `file`) OR paste text (`application/json` with `title`, `subject`, `text`) | Yes |
| `GET` | `/api/materials` | List user's uploaded materials | Yes |
| `GET` | `/api/materials/<material_id>` | Retrieve full extracted text & metadata | Yes |
| `DELETE` | `/api/materials/<material_id>` | Delete material and local uploaded file | Yes |

---

## 4. AI Summaries
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/summaries/generate` | Generate 7-part structured summary (`{"material_id": "..."}`) | Yes |
| `GET` | `/api/summaries` | List summaries (optional `?material_id=...`) | Yes |
| `GET` | `/api/summaries/<summary_id>` | Retrieve specific summary | Yes |

---

## 5. Interactive Flashcards
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/flashcards/generate` | Generate flashcards (`material_id`, `count`, optional `topic`) | Yes |
| `GET` | `/api/flashcards` | List flashcards (optional `?material_id=...&status=...`) | Yes |
| `PUT` | `/api/flashcards/<flashcard_id>` | Update card status (`unreviewed`, `known`, `needs_revision`) | Yes |

---

## 6. Quizzes & Server-Side Evaluation
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/quizzes/generate` | Generate quiz (`material_id`, `question_type`: `mcq` \| `true_false` \| `short_answer`, `num_questions`, `difficulty`, optional `topic`). **Never exposes answer key.** | Yes |
| `GET` | `/api/quizzes/<quiz_id>` | Fetch unsubmitted quiz questions (sanitized, no answers) | Yes |
| `POST` | `/api/quizzes/<quiz_id>/submit` | Submit `{"answers": {"q_1": "..."}}` for server-side grading | Yes |
| `GET` | `/api/quizzes/history` | List user's completed quiz results | Yes |
| `GET` | `/api/quizzes/<quiz_id>/results` | Retrieve detailed evaluation for a submitted quiz | Yes |

---

## 7. Adaptive 7-Day Study Schedule
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/schedule/generate` | Generate 7-day plan (`daily_hours`, optional `exam_date`, optional `topics`). Uses Groq AI with rule-based fallback. | Yes |
| `GET` | `/api/schedule` | Fetch latest saved study schedule | Yes |
| `PUT` | `/api/schedule/<schedule_id>/tasks/<task_id>` | Toggle or set `completed` boolean for a day (`day_1`..`day_7`) | Yes |

---

## 8. Performance Analytics
| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/analytics/overview` | Overall counts, average score, recent materials/quizzes, weak topics | Yes |
| `GET` | `/api/analytics/performance` | Quiz score trend & topic-wise mastery percentages | Yes |
| `GET` | `/api/analytics/weak-topics` | Detailed list of weak topics (< 70% accuracy) | Yes |
