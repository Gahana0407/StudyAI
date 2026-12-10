# StudyAI — System Architecture

## 1. High-Level Architecture
StudyAI follows a clean three-tier client–server architecture with decoupled AI and persistence services:

```
+-------------------------------------------------------------------+
|                     React + Vite Frontend                         |
|  (Pages, AuthContext, ToastContext, Chart.js, Axios API Client)   |
+---------------------------------+---------------------------------+
                                  | HTTP/REST + Bearer Token (JSON)
                                  v
+-------------------------------------------------------------------+
|                       Flask REST Backend                          |
|  Blueprints: auth | materials | summaries | flashcards |          |
|              quizzes | schedule | analytics                       |
+-------+-------------------------+-------------------------+-------+
        |                         |                         |
        v                         v                         v
+---------------+       +-------------------+     +-----------------+
| Document Svc  |       |  GroqAIService    |     | StorageService  |
| PyPDF2 /      |       |  (Groq SDK)       |     | FirebaseStorage |
| python-docx   |       |  JSON Prompting   |     | + Local JSON    |
+---------------+       +-------------------+     | Fallback        |
                                                  +-----------------+
```

## 2. How React Communicates with Flask
1. The frontend uses a centralized Axios instance in `frontend/src/services/api.js` configured via `VITE_API_BASE_URL` (default `http://localhost:5000/api`, with Vite dev proxy fallback for `/api`).
2. After login or registration, the Flask backend returns a signed `itsdangerous` Bearer token.
3. React stores the token in `localStorage` and attaches `Authorization: Bearer <token>` on every API request via an Axios request interceptor.
4. If the backend responds with `401 Unauthorized`, the Axios response interceptor clears the session and redirects the user to `/login`.
5. Flask-CORS permits requests from `http://localhost:5173`.

## 3. How Flask Communicates with Groq AI
1. `backend/services/groq_service.py` wraps the official `groq` Python SDK using `GROQ_API_KEY` and `GROQ_MODEL` (default `llama-3.3-70b-versatile`) loaded from `.env` by `backend/config.py`.
2. Long study materials are safely trimmed within `MAX_AI_INPUT_CHARS` (default `18000` characters) at sentence boundaries to respect model token limits.
3. Every AI capability (summary, flashcards, MCQ, True/False, Short Answer, short-answer grading, and 7-day scheduling) uses dedicated structured JSON prompts.
4. Responses are stripped of markdown code fences, parsed, and validated against expected schemas. Rate limits, network failures, missing keys, and malformed JSON are converted into structured `AIServiceError` responses so the server never crashes.
5. **Security**: `GROQ_API_KEY` stays strictly on the Flask backend and is never sent to the browser.

## 4. How Firebase Firestore Stores Data (with Local JSON Fallback)
1. `backend/services/storage_service.py` implements an abstract `StorageBackend` with two concrete implementations: `FirebaseStorage` and `LocalJSONStorage`.
2. At startup, `StorageService` checks `FIREBASE_CREDENTIALS_PATH`. If valid, it initializes Firebase Admin SDK (`firebase_admin.credentials.Certificate`) and connects to Firestore.
3. If credentials are missing or invalid, `StorageService` automatically activates `LocalJSONStorage` (one JSON file per collection under `backend/data/`).
4. **Zero Silent Data Loss**: Every `insert` and `update` is mirrored locally while also writing to Firestore. If Firestore becomes temporarily unreachable, reads and writes automatically fall back to `LocalJSONStorage`.
5. Uploaded binary documents (`.pdf`, `.docx`, `.txt`) are stored on disk under `backend/uploads/`, while only metadata and extracted text are stored in Firestore/JSON.

## 5. Quiz Security Architecture
- When `POST /api/quizzes/generate` creates a quiz, `correct_answer` and `explanation` are saved inside the backend `quizzes` collection.
- Before sending the quiz to React, `sanitize_quiz_for_client()` strips `correct_answer` and `explanation`.
- Grading happens exclusively on the server inside `POST /api/quizzes/<quiz_id>/submit`, which prevents duplicate submissions (`409 Conflict`) and calculates scores, weak topics, and feedback server-side.
