"""Study Material Upload, Extraction, Viewing & Deletion Routes."""

import os
from flask import Blueprint, current_app, g, jsonify, request
from models.schemas import generate_id, new_material_record
from services.document_service import DocumentValidationError, process_uploaded_file
from utils.auth import check_ownership, require_auth

materials_bp = Blueprint("materials", __name__, url_prefix="/api/materials")


@materials_bp.post("/upload")
@require_auth
def upload_material():
    """
    Accept either:
    1. Multipart form-data with `file` (PDF, DOCX, TXT) + optional `title`, `subject`
    2. JSON or form-data with pasted `text` + `title`, `subject`
    """
    upload_folder = current_app.config["UPLOAD_FOLDER"]

    if "file" in request.files and request.files["file"].filename:
        uploaded_file = request.files["file"]
        title = (request.form.get("title") or "").strip()
        subject = (request.form.get("subject") or "General").strip()
        prefix = generate_id("file")

        try:
            safe_name, file_type, file_size, saved_path, extracted_text = process_uploaded_file(
                uploaded_file, upload_folder, prefix
            )
        except DocumentValidationError as exc:
            return jsonify({"error": str(exc), "code": "INVALID_DOCUMENT"}), 400

        if not title:
            title = os.path.splitext(safe_name)[0].replace("_", " ").replace("-", " ").title()

        record = new_material_record(
            user_id=g.user_id,
            title=title,
            filename=safe_name,
            file_type=file_type,
            file_size=file_size,
            extracted_text=extracted_text,
            storage_path=saved_path,
            subject=subject,
        )
    else:
        data = request.get_json(silent=True) if request.is_json else request.form
        pasted_text = (data.get("text") or "").strip()
        title = (data.get("title") or "").strip()
        subject = (data.get("subject") or "General").strip()

        if len(pasted_text) < 20:
            return (
                jsonify(
                    {
                        "error": "Please upload a PDF/DOCX/TXT file or paste at least 20 characters of study text.",
                        "code": "INVALID_DOCUMENT",
                    }
                ),
                400,
            )

        if not title:
            title = "Pasted Study Notes"

        record = new_material_record(
            user_id=g.user_id,
            title=title,
            filename="pasted_notes.txt",
            file_type="txt",
            file_size=len(pasted_text.encode("utf-8")),
            extracted_text=pasted_text,
            storage_path="",
            subject=subject,
        )

    current_app.storage.insert("materials", record["id"], record)
    return jsonify({"material": record, "message": "Study material saved successfully."}), 201


@materials_bp.get("")
@require_auth
def list_materials():
    items = current_app.storage.list_by_field("materials", "user_id", g.user_id)
    # Return concise metadata + preview in list view
    summarized = []
    for item in items:
        copy_item = dict(item)
        text = copy_item.get("extracted_text", "")
        copy_item["preview"] = text[:240] + ("..." if len(text) > 240 else "")
        summarized.append(copy_item)
    return jsonify({"materials": summarized}), 200


@materials_bp.get("/<material_id>")
@require_auth
def get_material(material_id: str):
    item = current_app.storage.get("materials", material_id)
    if not item:
        return jsonify({"error": "Study material not found."}), 404
    if not check_ownership(item, g.user_id):
        return jsonify({"error": "Access denied."}), 403
    return jsonify({"material": item}), 200


@materials_bp.delete("/<material_id>")
@require_auth
def delete_material(material_id: str):
    item = current_app.storage.get("materials", material_id)
    if not item:
        return jsonify({"error": "Study material not found."}), 404
    if not check_ownership(item, g.user_id):
        return jsonify({"error": "Access denied."}), 403

    storage_path = item.get("storage_path", "")
    if storage_path and os.path.exists(storage_path):
        try:
            os.remove(storage_path)
        except OSError:
            pass

    current_app.storage.delete("materials", material_id)
    return jsonify({"message": "Study material deleted successfully."}), 200
