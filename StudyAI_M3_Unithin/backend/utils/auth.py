"""
Authentication & Request Helpers
--------------------------------
Provides the `@require_auth` decorator for protecting routes and
ensuring strict per-user data isolation.
"""

from functools import wraps
from flask import current_app, g, jsonify, request
from services.auth_service import AuthError


def require_auth(fn):
    """Protect a Flask route by validating the Bearer token in Authorization header."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        token = ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()

        try:
            user = current_app.auth_service.verify_token(token)
        except AuthError as exc:
            return jsonify({"error": exc.message, "code": "UNAUTHORIZED"}), exc.status_code

        g.current_user = user
        g.user_id = user["id"]
        return fn(*args, **kwargs)

    return wrapper


def check_ownership(record: dict, user_id: str) -> bool:
    """Verify that a stored record belongs to the authenticated user."""
    return bool(record and record.get("user_id") == user_id)
