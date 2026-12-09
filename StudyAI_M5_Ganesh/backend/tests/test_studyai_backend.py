"""
Comprehensive Automated Tests for StudyAI Backend
-------------------------------------------------
Tests all core modules:
- Health check
- Auth & per-user authorization isolation
- File upload, validation, & PDF/DOCX/TXT text extraction
- Groq AI service (missing key, malformed JSON, valid structured generation)
- Flashcard generation & status updates
- Quiz generation (no answer leakage!) & server-side evaluation
- Adaptive 7-day study scheduling (AI + rule-based fallback)
- Real-data analytics & weak-topic detection
- Local JSON storage & Firebase failure fallback
"""

import io
import json
import os
import sys
from unittest.mock import MagicMock

import docx
import pytest

# Ensure backend directory is on sys.path
BACKEND_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_ROOT not in sys.path:
    sys.path.insert(0, BACKEND_ROOT)

from app import create_app
from services.groq_service import AIServiceError, GroqAIService
from services.storage_service import StorageService


@pytest.fixture()
def app_instance(tmp_path):
    """Create an isolated Flask app instance with temporary storage folders."""
    upload_dir = tmp_path / "uploads"
    data_dir = tmp_path / "data"
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "UPLOAD_FOLDER": str(upload_dir),
            "DATA_FOLDER": str(data_dir),
            "GROQ_API_KEY": "",
            "FIREBASE_CREDENTIALS_PATH": "",
        }
    )
    return app


@pytest.fixture()
def client(app_instance):
    return app_instance.test_client()


def register_and_login(client, name="Alice Student", email="alice@example.com", password="password123"):
    resp = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert resp.status_code == 201
    data = resp.get_json()
    return data["user"], {"Authorization": f"Bearer {data['token']}"}


def build_minimal_pdf_bytes(text: str = "Photosynthesis converts sunlight into chemical energy in chloroplasts.") -> bytes:
    """Construct a valid minimal single-page PDF containing extractable text."""
    escaped = text.replace("(", "\\(").replace(")", "\\)")
    stream_content = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_content)} >>\nstream\n".encode("latin-1")
        + stream_content
        + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    buffer = io.BytesIO()
    buffer.write(b"%PDF-1.4\n")
    offsets = []
    for obj in objects:
        offsets.append(buffer.tell())
        buffer.write(obj)
    xref_start = buffer.tell()
    buffer.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets:
        buffer.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    buffer.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    return buffer.getvalue()


def build_docx_bytes(text: str) -> bytes:
    doc = docx.Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


# ----------------------------------------------------------------------
# 1. Health & Storage Fallback Tests
# ----------------------------------------------------------------------

def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "ok"
    assert body["ai_configured"] is False
    assert body["storage"]["mode"] == "local_json"
    assert body["storage"]["fallback_active"] is True


def test_storage_fallback_when_firebase_path_invalid(tmp_path):
    storage = StorageService(
        data_folder=str(tmp_path / "data"),
        firebase_credentials_path=str(tmp_path / "nonexistent-firebase.json"),
        firebase_project_id="demo-proj",
    )
    assert storage.mode == "local_json"
    assert storage.firebase is None
    saved = storage.insert("materials", "mat_1", {"user_id": "u1", "title": "Biology"})
    assert saved["id"] == "mat_1"
    assert storage.get("materials", "mat_1")["title"] == "Biology"


# ----------------------------------------------------------------------
# 2. Authentication & Per-User Authorization Tests
# ----------------------------------------------------------------------

def test_auth_flow_and_user_isolation(client, app_instance):
    user_a, headers_a = register_and_login(client, "Alice", "alice@test.com", "secret123")
    user_b, headers_b = register_and_login(client, "Bob", "bob@test.com", "secret123")

    # Verify password is never stored in plaintext
    raw_user = app_instance.storage.get("users", user_a["id"])
    assert raw_user["password_hash"] != "secret123"
    assert "password" not in raw_user

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Alice2", "email": "alice@test.com", "password": "password123"},
    )
    assert dup.status_code == 409

    # Login works
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "alice@test.com", "password": "secret123"},
    )
    assert login_resp.status_code == 200
    assert "token" in login_resp.get_json()

    # Protected route requires auth
    unauth = client.get("/api/materials")
    assert unauth.status_code == 401

    # User A creates a material; User B cannot read or delete it
    up = client.post(
        "/api/materials/upload",
        headers=headers_a,
        json={
            "title": "Alice Private Notes",
            "subject": "Physics",
            "text": "Newton's second law states that force equals mass times acceleration.",
        },
    )
    assert up.status_code == 201
    mat_id = up.get_json()["material"]["id"]

    assert client.get(f"/api/materials/{mat_id}", headers=headers_b).status_code == 403
    assert client.delete(f"/api/materials/{mat_id}", headers=headers_b).status_code == 403
    assert len(client.get("/api/materials", headers=headers_b).get_json()["materials"]) == 0


# ----------------------------------------------------------------------
# 3. Document Upload, Validation & Text Extraction Tests
# ----------------------------------------------------------------------

def test_file_uploads_pdf_docx_txt_and_validation(client):
    _, headers = register_and_login(client)

    # Invalid extension
    bad_ext = client.post(
        "/api/materials/upload",
        headers=headers,
        data={"file": (io.BytesIO(b"executable"), "malware.exe")},
        content_type="multipart/form-data",
    )
    assert bad_ext.status_code == 400

    # Empty file
    empty_txt = client.post(
        "/api/materials/upload",
        headers=headers,
        data={"file": (io.BytesIO(b""), "empty.txt")},
        content_type="multipart/form-data",
    )
    assert empty_txt.status_code == 400

    # Valid TXT upload
    txt_resp = client.post(
        "/api/materials/upload",
        headers=headers,
        data={
            "title": "Cell Biology TXT",
            "subject": "Biology",
            "file": (
                io.BytesIO(b"Mitochondria are the powerhouses of eukaryotic cells producing ATP."),
                "notes.txt",
            ),
        },
        content_type="multipart/form-data",
    )
    assert txt_resp.status_code == 201
    assert "Mitochondria" in txt_resp.get_json()["material"]["extracted_text"]

    # Valid DOCX upload
    docx_bytes = build_docx_bytes(
        "DNA replication is a semiconservative process catalyzed by DNA polymerase."
    )
    docx_resp = client.post(
        "/api/materials/upload",
        headers=headers,
        data={
            "title": "Genetics DOCX",
            "subject": "Biology",
            "file": (io.BytesIO(docx_bytes), "genetics.docx"),
        },
        content_type="multipart/form-data",
    )
    assert docx_resp.status_code == 201
    assert "semiconservative" in docx_resp.get_json()["material"]["extracted_text"]

    # Valid PDF upload
    pdf_bytes = build_minimal_pdf_bytes(
        "Photosynthesis converts solar energy into glucose inside plant chloroplasts."
    )
    pdf_resp = client.post(
        "/api/materials/upload",
        headers=headers,
        data={
            "title": "Plant Biology PDF",
            "subject": "Biology",
            "file": (io.BytesIO(pdf_bytes), "plants.pdf"),
        },
        content_type="multipart/form-data",
    )
    assert pdf_resp.status_code == 201
    assert "Photosynthesis" in pdf_resp.get_json()["material"]["extracted_text"]

    # Delete material
    mat_id = pdf_resp.get_json()["material"]["id"]
    del_resp = client.delete(f"/api/materials/{mat_id}", headers=headers)
    assert del_resp.status_code == 200
    assert client.get(f"/api/materials/{mat_id}", headers=headers).status_code == 404


# ----------------------------------------------------------------------
# 4. Groq AI Service Parsing & Error Handling Tests
# ----------------------------------------------------------------------

def test_groq_service_json_parsing_and_missing_key():
    ai_missing = GroqAIService(api_key="")
    with pytest.raises(AIServiceError) as exc_info:
        ai_missing.generate_summary("Some text", "Title")
    assert exc_info.value.code == "AI_NOT_CONFIGURED"

    # Parse fenced JSON cleanly
    parsed = GroqAIService._parse_json_response('```json\n{"topic_overview": "OK"}\n```')
    assert parsed["topic_overview"] == "OK"

    # Reject garbage JSON cleanly without crashing
    with pytest.raises(AIServiceError):
        GroqAIService._parse_json_response("Not valid json at all")


# ----------------------------------------------------------------------
# 5. Summary, Flashcards, Quiz Security, Evaluation, Schedule & Analytics
# ----------------------------------------------------------------------

def test_full_end_to_end_learning_workflow(client, app_instance):
    _, headers = register_and_login(client)

    # 1. Upload study material
    mat_resp = client.post(
        "/api/materials/upload",
        headers=headers,
        json={
            "title": "Operating Systems Scheduling",
            "subject": "Computer Science",
            "text": (
                "CPU scheduling decides which ready process runs next. Round Robin uses a fixed "
                "time quantum to ensure fairness. Shortest Job First minimizes average waiting time "
                "but can cause starvation for long processes. Deadlock requires mutual exclusion, "
                "hold and wait, no preemption, and circular wait."
            ),
        },
    )
    assert mat_resp.status_code == 201
    material_id = mat_resp.get_json()["material"]["id"]

    # 2. Without GROQ_API_KEY, summary generation cleanly returns 503 AI_NOT_CONFIGURED
    no_key_sum = client.post(
        "/api/summaries/generate",
        headers=headers,
        json={"material_id": material_id},
    )
    assert no_key_sum.status_code == 503
    assert no_key_sum.get_json()["code"] == "AI_NOT_CONFIGURED"

    # 3. Mock Groq responses for Summary, Flashcards, and Quizzes
    mock_ai = app_instance.ai_service
    mock_ai.api_key = "mock-key"
    mock_ai.client = MagicMock()

    mock_ai.generate_summary = MagicMock(
        return_value={
            "topic_overview": "Overview of CPU scheduling algorithms and deadlock conditions.",
            "important_concepts": ["Round Robin", "Shortest Job First", "Deadlock"],
            "key_definitions": [
                {"term": "Time Quantum", "definition": "Fixed CPU slice in Round Robin."}
            ],
            "main_principles": ["Preemptive vs non-preemptive scheduling"],
            "important_points": ["SJF minimizes average waiting time."],
            "short_revision_notes": ["4 Coffman conditions cause deadlock."],
            "conclusion": "Balanced scheduling prevents starvation and deadlock.",
        }
    )

    sum_resp = client.post(
        "/api/summaries/generate",
        headers=headers,
        json={"material_id": material_id},
    )
    assert sum_resp.status_code == 201
    summary_id = sum_resp.get_json()["summary"]["id"]
    assert client.get(f"/api/summaries/{summary_id}", headers=headers).status_code == 200

    # 4. Flashcards
    mock_ai.generate_flashcards = MagicMock(
        return_value=[
            {
                "question": "What does Round Robin use for fairness?",
                "answer": "A fixed time quantum.",
                "topic": "CPU Scheduling",
                "difficulty": "Easy",
            },
            {
                "question": "Name one risk of Shortest Job First.",
                "answer": "Starvation of long processes.",
                "topic": "Deadlock & Starvation",
                "difficulty": "Medium",
            },
        ]
    )
    fc_resp = client.post(
        "/api/flashcards/generate",
        headers=headers,
        json={"material_id": material_id, "count": 2},
    )
    assert fc_resp.status_code == 201
    cards = fc_resp.get_json()["flashcards"]
    assert len(cards) == 2

    upd_fc = client.put(
        f"/api/flashcards/{cards[0]['id']}",
        headers=headers,
        json={"status": "known"},
    )
    assert upd_fc.status_code == 200
    assert upd_fc.get_json()["flashcard"]["status"] == "known"

    # 5. Quiz Generation & Security Verification (NO answers leaked before submit!)
    mock_ai.generate_mcq_questions = MagicMock(
        return_value=[
            {
                "id": "q_1",
                "question": "Which algorithm uses a fixed time quantum?",
                "type": "mcq",
                "topic": "CPU Scheduling",
                "options": ["Round Robin", "FCFS", "SJF", "LIFO"],
                "correct_answer": "Round Robin",
                "explanation": "Round Robin cycles ready tasks with a fixed time quantum.",
            },
            {
                "id": "q_2",
                "question": "Which condition is NOT one of the 4 deadlock conditions?",
                "type": "mcq",
                "topic": "Deadlocks",
                "options": ["Circular Wait", "Mutual Exclusion", "Time Quantum", "Hold and Wait"],
                "correct_answer": "Time Quantum",
                "explanation": "Time Quantum belongs to Round Robin, not deadlock conditions.",
            },
        ]
    )

    quiz_resp = client.post(
        "/api/quizzes/generate",
        headers=headers,
        json={
            "material_id": material_id,
            "question_type": "mcq",
            "num_questions": 2,
            "difficulty": "medium",
        },
    )
    assert quiz_resp.status_code == 201
    quiz_payload = quiz_resp.get_json()["quiz"]
    assert len(quiz_payload["questions"]) == 2
    for q in quiz_payload["questions"]:
        assert "correct_answer" not in q
        assert "explanation" not in q

    # 6. Server-side Quiz Evaluation (1 right on CPU Scheduling, 1 wrong on Deadlocks -> weak topic!)
    quiz_id = quiz_payload["id"]
    submit_resp = client.post(
        f"/api/quizzes/{quiz_id}/submit",
        headers=headers,
        json={"answers": {"q_1": "Round Robin", "q_2": "Circular Wait"}},
    )
    assert submit_resp.status_code == 200
    result = submit_resp.get_json()["result"]
    assert result["score"] == 1.0
    assert result["max_score"] == 2
    assert result["percentage"] == 50.0
    assert "Deadlocks" in result["weak_topics"]

    # Duplicate submit blocked
    assert (
        client.post(
            f"/api/quizzes/{quiz_id}/submit",
            headers=headers,
            json={"answers": {"q_1": "Round Robin", "q_2": "Time Quantum"}},
        ).status_code
        == 409
    )

    # History & Results endpoints
    assert len(client.get("/api/quizzes/history", headers=headers).get_json()["history"]) == 1
    assert client.get(f"/api/quizzes/{quiz_id}/results", headers=headers).status_code == 200

    # 7. Adaptive 7-Day Study Schedule (test rule-based fallback by unconfiguring AI key)
    mock_ai.api_key = ""
    mock_ai.client = None
    sch_resp = client.post(
        "/api/schedule/generate",
        headers=headers,
        json={"daily_hours": 2.5, "exam_date": "2026-12-20"},
    )
    assert sch_resp.status_code == 201
    schedule = sch_resp.get_json()["schedule"]
    assert schedule["generation_mode"] == "rule_based_fallback"
    assert len(schedule["days"]) == 7
    assert "Deadlocks" in schedule["weak_topics"]

    # Mark Day 1 complete
    toggle_resp = client.put(
        f"/api/schedule/{schedule['id']}/tasks/day_1",
        headers=headers,
        json={"completed": True},
    )
    assert toggle_resp.status_code == 200
    assert toggle_resp.get_json()["schedule"]["days"][0]["completed"] is True

    # 8. Analytics calculated from real stored data
    overview = client.get("/api/analytics/overview", headers=headers).get_json()["overview"]
    assert overview["total_materials"] == 1
    assert overview["total_summaries"] == 1
    assert overview["total_flashcards"] == 2
    assert overview["flashcards_known"] == 1
    assert overview["total_quizzes"] == 1
    assert overview["average_quiz_score"] == 50.0
    assert overview["schedule_completed_days"] == 1

    weak_resp = client.get("/api/analytics/weak-topics", headers=headers).get_json()
    assert any(w["topic"] == "Deadlocks" for w in weak_resp["weak_topics"])


def test_short_answer_true_false_and_profile_update(client, app_instance):
    _, headers = register_and_login(client, "Sam", "sam@example.com", "pass1234")

    # Profile update
    prof_resp = client.put(
        "/api/auth/profile",
        headers=headers,
        json={"name": "Sam Updated", "daily_study_hours": 3.5, "target_exam_date": "2026-12-30"},
    )
    assert prof_resp.status_code == 200
    assert prof_resp.get_json()["user"]["daily_study_hours"] == 3.5

    # Create material
    mat_id = client.post(
        "/api/materials/upload",
        headers=headers,
        json={
            "title": "Database Indexing",
            "subject": "Databases",
            "text": "B-Tree indexes speed up range queries and equality lookups by keeping keys sorted.",
        },
    ).get_json()["material"]["id"]

    # Mock True/False & Short Answer generation
    mock_ai = app_instance.ai_service
    mock_ai.api_key = "mock-key"
    mock_ai.client = MagicMock()
    mock_ai.generate_true_false_questions = MagicMock(
        return_value=[
            {
                "id": "q_1",
                "question": "B-Tree indexes keep keys sorted.",
                "type": "true_false",
                "topic": "B-Trees",
                "options": ["True", "False"],
                "correct_answer": "True",
                "explanation": "B-Tree nodes store sorted keys.",
            }
        ]
    )
    tf_quiz = client.post(
        "/api/quizzes/generate",
        headers=headers,
        json={"material_id": mat_id, "question_type": "true_false", "num_questions": 1},
    ).get_json()["quiz"]
    assert "correct_answer" not in tf_quiz["questions"][0]
    tf_res = client.post(
        f"/api/quizzes/{tf_quiz['id']}/submit",
        headers=headers,
        json={"answers": {"q_1": "True"}},
    ).get_json()["result"]
    assert tf_res["percentage"] == 100.0

    # Short answer with offline heuristic fallback (AI key cleared before submit)
    mock_ai.generate_short_answer_questions = MagicMock(
        return_value=[
            {
                "id": "q_1",
                "question": "Why do B-Tree indexes speed up range queries?",
                "type": "short_answer",
                "topic": "Indexing",
                "correct_answer": "B-Tree indexes keep keys sorted in balanced tree nodes.",
                "explanation": "Sorted keys allow fast range scans.",
            }
        ]
    )
    sa_quiz = client.post(
        "/api/quizzes/generate",
        headers=headers,
        json={"material_id": mat_id, "question_type": "short_answer", "num_questions": 1},
    ).get_json()["quiz"]

    mock_ai.api_key = ""
    mock_ai.client = None
    sa_res = client.post(
        f"/api/quizzes/{sa_quiz['id']}/submit",
        headers=headers,
        json={"answers": {"q_1": "Because B-Tree indexes keep keys sorted in nodes."}},
    ).get_json()["result"]
    assert sa_res["evaluated_questions"][0]["evaluated_by"] == "fallback_heuristic"
    assert sa_res["evaluated_questions"][0]["is_correct"] is True


def test_storage_preserves_data_during_temporary_firebase_outage(tmp_path):
    storage = StorageService(data_folder=str(tmp_path / "data"))
    failing_fb = MagicMock()
    failing_fb.insert.side_effect = RuntimeError("Firestore unavailable")
    failing_fb.get.side_effect = RuntimeError("Firestore unavailable")
    storage.firebase = failing_fb
    storage.mode = "firebase"

    saved = storage.insert("materials", "mat_outage", {"user_id": "u1", "title": "Resilient Note"})
    assert saved["title"] == "Resilient Note"
    fetched = storage.get("materials", "mat_outage")
    assert fetched is not None
    assert fetched["title"] == "Resilient Note"

