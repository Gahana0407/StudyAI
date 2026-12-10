# StudyAI — Testing Report

## 1. Test Environment
- **Operating System:** Windows
- **Python Runtime:** Python 3.14.3 (`backend\venv\Scripts\python.exe`, `pytest 8.3.4`)
- **Frontend Build Tool:** Node.js v24.21.0, Vite v6.4.6

---

## 2. Backend Automated Test Suite (`pytest`)
**Command:** `backend\venv\Scripts\python.exe -m pytest backend\tests -v`  
**Result:** **8 passed, 0 failed** (1 deprecation warning from `PyPDF2`)

| Test Case | Scope Verified | Status |
| :--- | :--- | :--- |
| `test_health_endpoint` | `/api/health` returns `200`, storage mode, and AI status | PASSED |
| `test_storage_fallback_when_firebase_path_invalid` | Missing/invalid Firebase credentials fall back to Local JSON storage | PASSED |
| `test_auth_flow_and_user_isolation` | Registration, PBKDF2 password hashing, duplicate check (`409`), login, `401` unauthenticated guard, `403` cross-user isolation | PASSED |
| `test_file_uploads_pdf_docx_txt_and_validation` | Rejection of invalid extension & empty files, PDF (`PyPDF2`), DOCX (`python-docx`), and TXT extraction + deletion | PASSED |
| `test_groq_service_json_parsing_and_missing_key` | `AI_NOT_CONFIGURED` when key missing, fenced JSON extraction, malformed JSON handling | PASSED |
| `test_full_end_to_end_learning_workflow` | Upload -> 503 without key -> mocked AI summary -> flashcards & status -> quiz generation (verifying no `correct_answer` or `explanation` leaked) -> server evaluation & weak-topic flagging -> duplicate submit `409` -> rule-based 7-day schedule & task completion -> real analytics | PASSED |
| `test_short_answer_true_false_and_profile_update` | Profile update (`PUT /api/auth/profile`), True/False quiz, Short Answer offline heuristic grading fallback | PASSED |
| `test_storage_preserves_data_during_temporary_firebase_outage` | Automatic local JSON mirror & read fallback when simulated Firestore throws runtime errors | PASSED |

---

## 3. Frontend Production Build Verification
**Command:** `cd frontend; npm.cmd run build`  
**Result:** **Succeeded (`vite build` exit code 0)**
- Transformed 1,663 modules
- Generated production assets:
  - `frontend/dist/index.html`
  - `frontend/dist/assets/index-BNg1dSRC.css`
  - `frontend/dist/assets/index-BqfbEm65.js`

---

## 4. Live Backend HTTP Smoke Test
Started `backend/app.py` on port `5055` and exercised live HTTP requests end-to-end:
- `GET /api/health` -> `200 OK` (`local_json`)
- `POST /api/auth/register` -> `201 Created`
- `POST /api/materials/upload` -> `201 Created`
- `POST /api/schedule/generate` -> `201 Created` (`rule_based_fallback`, 7 days)
- `GET /api/analytics/overview` -> `200 OK` (`total_materials: 1`)

---

## 5. Scope Notes
- Groq AI responses in `test_studyai_backend.py` were mocked via `unittest.mock.MagicMock` because no live `GROQ_API_KEY` or external Firebase service-account key was present in this environment.
- Real live Groq API and Firebase Firestore connectivity should be tested after placing valid credentials into `.env`.
