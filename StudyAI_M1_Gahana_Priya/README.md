# StudyAI — AI-Powered Personalized Learning & Assessment Platform

StudyAI is a full-stack web application built with **React + Vite**, **Python + Flask**, **Groq AI (Llama 3.3 70B Versatile)**, and **Firebase Firestore (with automatic Local JSON fallback)** that helps students convert study materials into structured summaries, interactive flashcards, server-evaluated quizzes, adaptive 7-day study plans, and Chart.js performance analytics.

---

## Table of Contents
1. [Problem Statement](#problem-statement)
2. [Objectives](#objectives)
3. [Key Features](#key-features)
4. [Technologies Used](#technologies-used)
5. [System Architecture](#system-architecture)
6. [Folder Structure](#folder-structure)
7. [Installation & Environment Setup](#installation--environment-setup)
8. [Groq AI & Firebase Configuration](#groq-ai--firebase-configuration)
9. [Running the Application](#running-the-application)
10. [API Overview](#api-overview)
11. [Testing Instructions](#testing-instructions)
12. [Troubleshooting](#troubleshooting)
13. [Deployment & Remote Demo](#deployment--remote-demo)
14. [Future Enhancements](#future-enhancements)

---

## Problem Statement
Students often deal with dense lecture slides, textbooks, and unstructured notes that make active revision difficult. Without automated self-testing and weak-topic tracking, it is hard to know what to study next or how to structure weekly exam preparation.

## Objectives
- Extract clean text from uploaded **PDF**, **DOCX**, and **TXT** documents (or pasted notes).
- Generate structured **7-part AI summaries**, **interactive Q&A flashcards**, and **multi-format quizzes**.
- Evaluate quizzes securely on the server without leaking answers to the browser prior to submission.
- Identify weak topics (< 70% accuracy) and generate **adaptive 7-day study schedules**.
- Track academic progress through interactive **Chart.js** visualizations.

## Key Features
- **Authentication & Privacy**: Student registration/login with PBKDF2 password hashing, signed Bearer tokens, and strict per-user data isolation.
- **Document Upload & Text Extraction**: Drag-and-drop PDF/DOCX/TXT upload with extension/size validation, progress indicator, and pasted-text support.
- **AI Summary Generator**: 7-section structured summaries (Topic Overview, Important Concepts, Key Definitions, Main Principles, Important Points, Short Revision Notes, Conclusion) with Copy, Save, and Regenerate controls.
- **Interactive Flashcards**: 3D flip animation, shuffle, Next/Previous navigation, and mastery tracking (*Known* / *Need Revision*).
- **Quiz Center & Automated Grading**: MCQ, True/False, and Short Answer quizzes with customizable difficulty and question count. Short answers support AI semantic grading with an offline keyword-overlap fallback.
- **Adaptive 7-Day Study Planner**: Prioritizes weak topics and daily study hours using Groq AI, automatically falling back to a rule-based scheduler if AI is unavailable.
- **Analytics Dashboard**: Real metrics and Chart.js visualizations computed strictly from stored user records.

## Technologies Used
- **Frontend**: React 18, Vite, JavaScript, HTML5, CSS3, React Router DOM, Axios, Lucide React, Chart.js, React Chart.js 2
- **Backend**: Python, Flask, Flask-CORS, PyPDF2, python-docx, Werkzeug, itsdangerous, python-dotenv
- **AI Integration**: Groq Python SDK (`llama-3.3-70b-versatile`, configurable via `GROQ_MODEL`)
- **Database**: Firebase Admin SDK (Firestore) with automatic Local JSON Storage fallback
- **Testing**: Pytest

## System Architecture
- **React Frontend (`http://localhost:5173`)** communicates with **Flask REST API (`http://localhost:5000/api`)** using Axios with automatic `Authorization: Bearer <token>` headers.
- **Flask Backend** separates routes (`backend/routes/`), document extraction (`document_service.py`), Groq AI JSON prompting (`groq_service.py`), adaptive scheduling & analytics (`scheduler_service.py`), and storage (`storage_service.py`).
- Detailed diagrams and documentation are available in [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md), [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md), [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md), and [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md).

## Folder Structure
```text
StudyAI/
├── frontend/
│   ├── src/
│   │   ├── components/       # ProtectedRoute, LoadingSpinner, EmptyState
│   │   ├── context/          # AuthContext, ToastContext
│   │   ├── layouts/          # DashboardLayout (collapsible sidebar + topbar)
│   │   ├── pages/            # All 12 application pages
│   │   ├── services/         # Centralized Axios API service
│   │   ├── styles/           # Dark SaaS theme CSS
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── models/               # Schema builders & quiz sanitizer
│   ├── routes/               # Modular Flask blueprints
│   ├── services/             # Document, Groq AI, Auth, Storage, Scheduler services
│   ├── utils/                # Auth decorator & ownership checks
│   ├── tests/                # Pytest automated suite
│   ├── uploads/              # Uploaded document files
│   ├── data/                 # Local JSON storage collections
│   ├── app.py                # Flask entry point
│   ├── config.py             # Environment configuration
│   └── requirements.txt
├── docs/
│   ├── PROJECT_OVERVIEW.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── API_DOCUMENTATION.md
│   ├── DATABASE_SCHEMA.md
│   ├── SETUP_GUIDE.md
│   └── TESTING_REPORT.md
├── .env.example
├── .gitignore
├── README.md
└── run_project.bat
```

## Installation & Environment Setup
1. Copy `.env.example` to `.env`:
   ```cmd
   copy .env.example .env
   ```
2. **Python Environment Setup**:
   ```cmd
   cd backend
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. **React Setup**:
   ```cmd
   cd frontend
   npm install
   ```

## Groq AI & Firebase Configuration
- **Groq API**: Obtain a key from https://console.groq.com/keys and set `GROQ_API_KEY` in `.env` (keep `GROQ_MODEL=llama-3.3-70b-versatile` or your preferred supported Groq model).
- **Firebase Firestore (Optional)**: Download your Firebase service account JSON from Firebase Console → Project Settings → Service Accounts, save it outside `frontend/` (e.g., `backend/firebase-service-account.json`), and set `FIREBASE_PROJECT_ID` and `FIREBASE_CREDENTIALS_PATH` in `.env`.
- If Firebase is left unconfigured, StudyAI automatically uses **Local JSON Storage** (`backend/data/*.json`). See [docs/SETUP_GUIDE.md](docs/SETUP_GUIDE.md) for full details.

## Running the Application
### Option A: One-Click Windows Launcher
Double-click **`run_project.bat`** in the `StudyAI` root folder.

### Option B: Manual Commands
Terminal 1 (Backend):
```cmd
cd backend
venv\Scripts\python.exe app.py
```
Terminal 2 (Frontend):
```cmd
cd frontend
npm run dev
```
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:5000
- **Health Check**: http://localhost:5000/api/health

## API Overview
See [docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md) for full payloads across `/api/health`, `/api/auth/*`, `/api/materials/*`, `/api/summaries/*`, `/api/flashcards/*`, `/api/quizzes/*`, `/api/schedule/*`, and `/api/analytics/*`.

## Testing Instructions
Run the backend automated tests:
```cmd
backend\venv\Scripts\python.exe -m pytest backend\tests -v
```
Build the React production bundle to verify frontend compilation:
```cmd
cd frontend
npm run build
```
See [docs/TESTING_REPORT.md](docs/TESTING_REPORT.md) for recorded test outputs.

## Troubleshooting
- **PowerShell blocks `npm`**: Use `npm.cmd install` / `npm.cmd run dev` in PowerShell, or run commands in Command Prompt (`cmd.exe`).
- **`AI_NOT_CONFIGURED` (HTTP 503)**: Add your `GROQ_API_KEY` to `.env` and restart the Flask backend. Document uploads, rule-based scheduling, and analytics work without a key.
- **Scanned PDF returns empty text**: `PyPDF2` extracts text layers from digital PDFs; for image-only scans, use the **Paste Text** tab in Study Materials.

## Deployment & Remote Demo
- **Remote Demo**: Run `ngrok http 5173` while both servers are running (Vite proxies `/api` to Flask on port `5000`).
- **Production**: Build `frontend` with `npm run build` and serve Flask with a WSGI server (e.g., Waitress on Windows or Gunicorn on Linux) with strong `FLASK_SECRET_KEY` and HTTPS enabled.

## Future Enhancements
- OCR support (Tesseract) for scanned image PDFs.
- Spaced repetition scheduling (SM-2 algorithm) for flashcards.
- Export summaries and study plans as downloadable PDFs.
- Collaborative study groups and shared decks.
