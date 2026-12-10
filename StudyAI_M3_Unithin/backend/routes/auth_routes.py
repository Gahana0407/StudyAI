"""Authentication & User Profile Routes."""

from flask import Blueprint, current_app, g, jsonify, request
from services.auth_service import AuthError
from utils.auth import require_auth

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    try:
        user, token = current_app.auth_service.register(
            name=data.get("name", ""),
            email=data.get("email", ""),
            password=data.get("password", ""),
        )
        return jsonify({"user": user, "token": token}), 201
    except AuthError as exc:
        return jsonify({"error": exc.message, "code": "AUTH_ERROR"}), exc.status_code


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    try:
        user, token = current_app.auth_service.login(
            email=data.get("email", ""),
            password=data.get("password", ""),
        )
        return jsonify({"user": user, "token": token}), 200
    except AuthError as exc:
        return jsonify({"error": exc.message, "code": "AUTH_ERROR"}), exc.status_code


@auth_bp.post("/logout")
@require_auth
def logout():
    return jsonify({"message": "Logged out successfully."}), 200


@auth_bp.get("/me")
@require_auth
def me():
    public = current_app.auth_service.public_user(g.current_user)
    return jsonify({"user": public}), 200


@auth_bp.put("/profile")
@require_auth
def update_profile():
    data = request.get_json(silent=True) or {}
    updated = current_app.auth_service.update_profile(g.user_id, data)
    if not updated:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"user": updated}), 200
