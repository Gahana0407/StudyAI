"""
Authentication Service for StudyAI
----------------------------------
Handles user registration, login, password hashing (Werkzeug),
and signed Bearer token creation/verification (itsdangerous).
Never stores plaintext passwords.
"""

from typing import Any, Dict, Optional, Tuple
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from models.schemas import new_user_record, utc_now_iso
from services.storage_service import StorageService


class AuthError(Exception):
    """Raised on authentication or authorization errors."""

    def __init__(self, message: str, status_code: int = 401):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class AuthService:
    """Backend authentication service backed by StorageService."""

    def __init__(self, storage: StorageService, secret_key: str, token_max_age: int):
        self.storage = storage
        self.serializer = URLSafeTimedSerializer(secret_key, salt="studyai-auth-token")
        self.token_max_age = token_max_age

    def register(self, name: str, email: str, password: str) -> Tuple[Dict[str, Any], str]:
        """Validate inputs, hash password, persist user, and return (user_public, token)."""
        clean_name = (name or "").strip()
        clean_email = (email or "").strip().lower()
        raw_password = password or ""

        if len(clean_name) < 2:
            raise AuthError("Name must be at least 2 characters long.", status_code=400)
        if "@" not in clean_email or "." not in clean_email:
            raise AuthError("Please enter a valid email address.", status_code=400)
        if len(raw_password) < 6:
            raise AuthError("Password must be at least 6 characters long.", status_code=400)

        existing = self.storage.find_one("users", "email", clean_email)
        if existing:
            raise AuthError("An account with this email already exists.", status_code=409)

        password_hash = generate_password_hash(raw_password)
        user = new_user_record(clean_name, clean_email, password_hash)
        self.storage.insert("users", user["id"], user)

        token = self.create_token(user["id"], user["email"])
        return self.public_user(user), token

    def login(self, email: str, password: str) -> Tuple[Dict[str, Any], str]:
        """Verify credentials and return (user_public, token)."""
        clean_email = (email or "").strip().lower()
        raw_password = password or ""

        if not clean_email or not raw_password:
            raise AuthError("Email and password are required.", status_code=400)

        user = self.storage.find_one("users", "email", clean_email)
        if not user or not check_password_hash(user.get("password_hash", ""), raw_password):
            raise AuthError("Invalid email or password.", status_code=401)

        token = self.create_token(user["id"], user["email"])
        return self.public_user(user), token

    def create_token(self, user_id: str, email: str) -> str:
        """Create a signed token containing user_id and email."""
        return self.serializer.dumps({"user_id": user_id, "email": email})

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify token signature & expiry and return the authenticated user record."""
        if not token:
            raise AuthError("Authentication token is missing.", status_code=401)
        try:
            payload = self.serializer.loads(token, max_age=self.token_max_age)
        except SignatureExpired as exc:
            raise AuthError("Session expired. Please log in again.", status_code=401) from exc
        except BadSignature as exc:
            raise AuthError("Invalid authentication token.", status_code=401) from exc

        user_id = payload.get("user_id")
        user = self.storage.get("users", user_id) if user_id else None
        if not user:
            raise AuthError("Authenticated user no longer exists.", status_code=401)
        return user

    def update_profile(
        self, user_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update non-sensitive user profile preferences."""
        allowed: Dict[str, Any] = {"updated_at": utc_now_iso()}
        if "name" in updates and str(updates["name"]).strip():
            allowed["name"] = str(updates["name"]).strip()
        if "daily_study_hours" in updates:
            try:
                hours = float(updates["daily_study_hours"])
                allowed["daily_study_hours"] = max(0.5, min(16.0, hours))
            except (TypeError, ValueError):
                pass
        if "target_exam_date" in updates:
            allowed["target_exam_date"] = str(updates["target_exam_date"] or "").strip()

        updated = self.storage.update("users", user_id, allowed)
        return self.public_user(updated) if updated else None

    @staticmethod
    def public_user(user: Dict[str, Any]) -> Dict[str, Any]:
        """Strip password_hash before returning user info to clients."""
        return {
            "id": user.get("id"),
            "name": user.get("name"),
            "email": user.get("email"),
            "daily_study_hours": user.get("daily_study_hours", 2.0),
            "target_exam_date": user.get("target_exam_date", ""),
            "created_at": user.get("created_at"),
            "updated_at": user.get("updated_at"),
        }
