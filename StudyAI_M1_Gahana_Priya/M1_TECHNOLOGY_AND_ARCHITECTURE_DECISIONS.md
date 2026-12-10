# M1 – Technology Selection and System Architecture

## Technologies identified in the supplied project

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18 | Component-based interface |
| Build tooling | Vite | Development server and production build |
| Routing | React Router DOM | Page navigation |
| HTTP client | Axios | API requests |
| UI | HTML, CSS, JavaScript | Interface and styling |
| Charts | Chart.js, react-chartjs-2 | Learning analytics |
| Backend | Python, Flask, Flask-CORS | REST API and application logic |
| Document extraction | PyPDF2, python-docx | PDF and DOCX text extraction |
| AI | Groq Python SDK | Summaries, flashcards, quizzes and planning |
| Persistence | Firebase Admin SDK / Local JSON | Firestore with local fallback |
| Authentication | Werkzeug, itsdangerous | Password hashing and signed tokens |
| Testing | pytest | Backend tests |

## Three-tier architecture
1. Presentation tier: React + Vite pages, contexts, layouts and Axios API client.
2. Application tier: Flask application, REST blueprints, authentication, document processing,
   AI service, scheduling and analytics services.
3. Data/external-service tier: Firebase Firestore when configured, Local JSON fallback,
   local uploaded-file storage and Groq AI API.

## Main request flow
Browser / React page → Axios API client → Flask REST endpoint → authentication and validation →
feature service → Groq AI and/or storage service → JSON response → React page.

## Security and reliability decisions documented in the project
- Groq API key remains on the backend.
- Authentication token is attached by the Axios client.
- User ownership is checked for protected records.
- Quiz answer keys are removed from responses before submission.
- Local JSON storage is available when Firebase is not configured or unavailable.

See docs/SYSTEM_ARCHITECTURE.md, docs/DATABASE_SCHEMA.md and docs/API_DOCUMENTATION.md.
