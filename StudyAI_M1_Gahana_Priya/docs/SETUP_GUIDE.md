# StudyAI — Beginner Setup Guide

Follow these step-by-step instructions to run **StudyAI** locally on Windows (or macOS/Linux).

---

## 1. Prerequisites
- **Python 3.10+** (verified on Python 3.14.3): https://www.python.org/downloads/ (check *"Add Python to PATH"* during installation)
- **Node.js 18+ and npm**: https://nodejs.org/
- **Git** (optional, for version control): https://git-scm.com/

---

## 2. Environment Configuration (`.env`)
1. Copy `.env.example` to `.env` in the project root:
   ```cmd
   copy .env.example .env
   ```
2. Open `.env` in VS Code and configure:
   - `FLASK_SECRET_KEY`: Set any long random string (e.g., generated via Python `secrets.token_hex(32)`).
   - `GROQ_API_KEY`: Get a free API key from https://console.groq.com/keys.
   - `GROQ_MODEL`: Leave as `llama-3.3-70b-versatile` (or update to any active Groq chat model).
   - `VITE_API_BASE_URL`: Keep as `http://localhost:5000/api`.

> **Running without API keys:** StudyAI starts cleanly in **Local Fallback Mode** even if `GROQ_API_KEY` and Firebase are left blank. Document uploads, text extraction, authentication, rule-based 7-day scheduling, and analytics work immediately; AI summaries, flashcards, and quiz generation will display a clear prompt until `GROQ_API_KEY` is added.

---

## 3. Optional Firebase Firestore Setup
1. Open the [Firebase Console](https://console.firebase.google.com/) and create a project.
2. Enable **Cloud Firestore** in Production or Test mode.
3. Go to **Project Settings → Service Accounts → Generate new private key**.
4. Save the downloaded JSON file as `backend/firebase-service-account.json` (**do not place it inside `frontend/` and never commit it to Git**).
5. Update `.env`:
   ```env
   FIREBASE_PROJECT_ID=your-project-id
   FIREBASE_CREDENTIALS_PATH=backend/firebase-service-account.json
   ```

---

## 4. Quick Start on Windows (`run_project.bat`)
Double-click **`run_project.bat`** in the `StudyAI` root folder (or run it from Command Prompt). It will:
1. Verify Python and Node.js are installed.
2. Create `.env` from `.env.example` if missing.
3. Create `backend\venv` and install Python dependencies if needed.
4. Install `frontend\node_modules` if needed.
5. Open two terminal windows running Flask (`http://localhost:5000`) and Vite (`http://localhost:5173`).

---

## 5. Manual Setup Commands

### Backend (Terminal 1)
```cmd
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Verify backend health in your browser: `http://localhost:5000/api/health`

### Frontend (Terminal 2)
```cmd
cd frontend
npm install
npm run dev
```
Open the app in your browser: `http://localhost:5173`

> **PowerShell Note:** If Windows PowerShell blocks `npm` scripts with an `UnauthorizedAccess` execution policy error, run `npm.cmd install` and `npm.cmd run dev` (or use Command Prompt `cmd.exe`).

---

## 6. Optional Remote Demo with ngrok
To share your local StudyAI frontend/backend temporarily for a demo:
1. Install ngrok (https://ngrok.com/).
2. Run `ngrok http 5173` (Vite proxies `/api` requests automatically to `http://localhost:5000`).
