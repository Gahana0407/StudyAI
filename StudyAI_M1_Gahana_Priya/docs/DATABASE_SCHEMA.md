# StudyAI — Database Schema

StudyAI organizes data into **7 collections** (stored identically in Firebase Firestore documents or Local JSON files inside `backend/data/`). Every record contains a unique string `id` and UTC ISO-8601 timestamps.

---

## 1. `users`
Stores registered student accounts and preferences. Passwords are always hashed with Werkzeug PBKDF2 (`password_hash`)—never stored in plaintext.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`usr_<hex>`) |
| `name` | string | Student display name |
| `email` | string | Lowercase unique email address |
| `password_hash` | string | Salted PBKDF2 password hash |
| `daily_study_hours` | number | Default daily study hours (e.g. `2.0`) |
| `target_exam_date` | string | Optional `YYYY-MM-DD` target date |
| `created_at` | string | ISO-8601 UTC timestamp |
| `updated_at` | string | ISO-8601 UTC timestamp |

---

## 2. `materials`
Stores uploaded or pasted study material metadata and extracted text. Binary files are kept in `backend/uploads/`, not inside Firestore documents.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`mat_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `title` | string | Material title |
| `subject` | string | Subject or course tag |
| `filename` | string | Sanitized original filename |
| `file_type` | string | `pdf`, `docx`, or `txt` |
| `file_size` | number | Size in bytes |
| `word_count` | number | Extracted word count |
| `char_count` | number | Extracted character count |
| `extracted_text` | string | Full extracted plain text |
| `storage_path` | string | Local filesystem path (empty for pasted notes) |
| `created_at` | string | ISO-8601 UTC timestamp |

---

## 3. `summaries`
Stores 7-part structured AI study summaries.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`sum_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `material_id` | string | Referenced `materials.id` |
| `material_title` | string | Title snapshot |
| `topic_overview` | string | High-level summary paragraph |
| `important_concepts` | array[string] | Core concepts |
| `key_definitions` | array[object] | `[{ "term": string, "definition": string }]` |
| `main_principles` | array[string] | Fundamental rules/principles |
| `important_points` | array[string] | Key takeaways |
| `short_revision_notes` | array[string] | Quick recall bullets |
| `conclusion` | string | Closing synthesis |
| `model_used` | string | Groq model identifier |
| `created_at` | string | ISO-8601 UTC timestamp |

---

## 4. `flashcards`
Stores Q&A flashcards and mastery tracking status.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`fc_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `material_id` | string | Referenced `materials.id` |
| `material_title` | string | Title snapshot |
| `question` | string | Front-of-card prompt |
| `answer` | string | Back-of-card answer |
| `topic` | string | Sub-topic label |
| `difficulty` | string | `Easy`, `Medium`, or `Hard` |
| `status` | string | `unreviewed`, `known`, or `needs_revision` |
| `review_count` | number | Number of times reviewed |
| `created_at` | string | ISO-8601 UTC timestamp |
| `updated_at` | string | ISO-8601 UTC timestamp |

---

## 5. `quizzes`
Stores generated quizzes including the **server-side answer key** (`correct_answer` and `explanation` are stripped before sending to the client prior to submission).

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`quiz_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `material_id` | string | Referenced `materials.id` |
| `material_title` | string | Title snapshot |
| `topic` | string | Selected or material topic |
| `difficulty` | string | `Easy`, `Medium`, or `Hard` |
| `question_type` | string | `mcq`, `true_false`, or `short_answer` |
| `question_count` | number | Number of questions |
| `questions` | array[object] | Question objects (`id`, `question`, `type`, `topic`, `options`, `correct_answer`, `explanation`) |
| `submitted` | boolean | Whether the quiz has been evaluated |
| `created_at` | string | ISO-8601 UTC timestamp |

---

## 6. `quiz_results`
Stores graded quiz attempts, per-question feedback, and flagged weak topics.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`res_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `quiz_id` | string | Referenced `quizzes.id` |
| `material_id` | string | Referenced `materials.id` |
| `material_title` | string | Title snapshot |
| `topic` | string | Quiz topic |
| `difficulty` | string | Difficulty level |
| `question_type` | string | Question format |
| `score` | number | Earned points (supports partial credit for short answers) |
| `max_score` | number | Maximum possible points |
| `percentage` | number | Percentage score (`0.0` to `100.0`) |
| `evaluated_questions` | array[object] | Detailed per-question evaluation, feedback, `uncertain` flag |
| `weak_topics` | array[string] | Topics scoring `< 70%` |
| `feedback` | string | Overall performance feedback |
| `created_at` | string | ISO-8601 UTC timestamp |

---

## 7. `study_schedules`
Stores personalized 7-day study plans and daily completion checkboxes.

| Field | Type | Description |
| :--- | :--- | :--- |
| `id` | string | Unique ID (`sch_<hex>`) |
| `user_id` | string | Owner `users.id` |
| `daily_hours` | number | Planned study hours per day |
| `exam_date` | string | Optional target exam date |
| `weak_topics` | array[string] | Prioritized weak topics |
| `generation_mode` | string | `groq_ai` or `rule_based_fallback` |
| `days` | array[object] | 7 day tasks (`id`, `day`, `day_label`, `topic`, `duration_minutes`, `priority`, `learning_activity`, `revision_task`, `completed`) |
| `created_at` | string | ISO-8601 UTC timestamp |
| `updated_at` | string | ISO-8601 UTC timestamp |
