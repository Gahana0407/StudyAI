# M1 – Requirement Analysis and Project Scope

## Project purpose
StudyAI is a web application that turns study materials (PDF, DOCX, TXT files or pasted notes) into
structured summaries, interactive flashcards, quizzes, adaptive seven-day study schedules and
learning-performance analytics.

## Problem statement
Students may have lengthy and scattered notes, rely on passive reading, struggle to identify weak
topics, and lack a structured study plan based on quiz performance.

## Target users
- University and high-school students preparing for examinations.
- Self-learners organizing technical notes and course materials.

## Functional requirements
1. Users can register, sign in and access their own study records.
2. Users can upload PDF, DOCX and TXT files or paste study text.
3. The system validates uploaded file type and size and extracts readable text.
4. Users can request structured AI-generated summaries.
5. Users can generate and review question-and-answer flashcards.
6. Users can generate MCQ, True/False and short-answer quizzes.
7. Quiz answers are evaluated on the backend; answer keys are not exposed before submission.
8. The system identifies weak topics and records quiz performance.
9. Users can generate a personalized seven-day study schedule and mark tasks complete.
10. Users can view learning progress and performance analytics.
11. Records are stored per user using Firebase Firestore when configured, with Local JSON fallback.

## Non-functional requirements
- Security: password hashing, signed authentication tokens, user-scoped access and server-side quiz grading.
- Reliability: local storage fallback when Firebase is not configured or unavailable.
- Usability: clear navigation and feedback for upload, generation, quiz and schedule workflows.
- Maintainability: modular React pages and Flask blueprints/services.
- Performance: limit uploaded document size and bound text sent to the AI service.
- Compatibility: browser-based frontend and local development support on Windows.

## Constraints and scope notes
- The supplied archive is a local-development web application; no verified cloud-hosting configuration was found.
- Firebase is optional; Local JSON Storage is the fallback.
- AI generation requires a separately configured Groq API key.
- The setup guide does not describe OCR for scanned-image PDFs.

## Acceptance criteria
- A user can register and sign in.
- A supported document can be uploaded and text extracted.
- Summary and flashcard generation can be requested when Groq is configured.
- Quizzes can be generated and graded by the backend.
- A seven-day schedule and analytics can be displayed.
- The system can operate with Local JSON Storage when Firebase is not configured.

Source basis: supplied docs/PROJECT_OVERVIEW.md, README.md, docs/SYSTEM_ARCHITECTURE.md,
docs/API_DOCUMENTATION.md and the supplied implementation structure. This is a requirements
summary prepared from the existing implementation, not proof of independent authorship.
