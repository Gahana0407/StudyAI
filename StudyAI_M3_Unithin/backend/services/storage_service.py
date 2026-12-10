"""
Storage Service Abstraction for StudyAI
---------------------------------------
Supports Firebase Firestore (via Firebase Admin SDK) with automatic
fallback to Local JSON Storage when Firebase is not configured or
temporarily unavailable.

Collections:
- users
- materials
- summaries
- flashcards
- quizzes
- quiz_results
- study_schedules
"""

import json
import logging
import os
import threading
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

COLLECTIONS = [
    "users",
    "materials",
    "summaries",
    "flashcards",
    "quizzes",
    "quiz_results",
    "study_schedules",
]


class StorageBackend(ABC):
    """Abstract storage interface implemented by Firebase and Local JSON backends."""

    @abstractmethod
    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Insert or overwrite a document by ID."""

    @abstractmethod
    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single document by ID, or None if not found."""

    @abstractmethod
    def list_by_field(
        self, collection: str, field: str, value: Any
    ) -> List[Dict[str, Any]]:
        """Return all documents where `field == value`."""

    @abstractmethod
    def find_one(
        self, collection: str, field: str, value: Any
    ) -> Optional[Dict[str, Any]]:
        """Return the first document where `field == value`, or None."""

    @abstractmethod
    def update(
        self, collection: str, doc_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Update fields of an existing document and return the updated record."""

    @abstractmethod
    def delete(self, collection: str, doc_id: str) -> bool:
        """Delete a document by ID. Returns True if deleted."""


class LocalJSONStorage(StorageBackend):
    """
    Thread-safe local JSON file storage backend.
    Stores one JSON file per collection inside `data_folder`.
    """

    def __init__(self, data_folder: str):
        self.data_folder = data_folder
        os.makedirs(self.data_folder, exist_ok=True)
        self._lock = threading.RLock()
        self._ensure_collections()

    def _file_path(self, collection: str) -> str:
        if collection not in COLLECTIONS:
            raise ValueError(f"Unsupported collection: {collection}")
        return os.path.join(self.data_folder, f"{collection}.json")

    def _ensure_collections(self) -> None:
        with self._lock:
            for col in COLLECTIONS:
                path = self._file_path(col)
                if not os.path.exists(path):
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump({}, f, indent=2)

    def _read_collection(self, collection: str) -> Dict[str, Dict[str, Any]]:
        path = self._file_path(collection)
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError) as exc:
            logger.error("Failed reading local JSON collection %s: %s", collection, exc)
            return {}

    def _write_collection(
        self, collection: str, data: Dict[str, Dict[str, Any]]
    ) -> None:
        path = self._file_path(collection)
        tmp_path = f"{path}.tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, path)

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            store = self._read_collection(collection)
            record = dict(data)
            record["id"] = doc_id
            store[doc_id] = record
            self._write_collection(collection, store)
            return record

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            store = self._read_collection(collection)
            item = store.get(doc_id)
            return dict(item) if item else None

    def list_by_field(
        self, collection: str, field: str, value: Any
    ) -> List[Dict[str, Any]]:
        with self._lock:
            store = self._read_collection(collection)
            results = [
                dict(doc) for doc in store.values() if doc.get(field) == value
            ]
            results.sort(key=lambda d: d.get("created_at", ""), reverse=True)
            return results

    def find_one(
        self, collection: str, field: str, value: Any
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            store = self._read_collection(collection)
            for doc in store.values():
                if doc.get(field) == value:
                    return dict(doc)
            return None

    def update(
        self, collection: str, doc_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        with self._lock:
            store = self._read_collection(collection)
            if doc_id not in store:
                return None
            updated = dict(store[doc_id])
            updated.update(updates)
            store[doc_id] = updated
            self._write_collection(collection, store)
            return updated

    def delete(self, collection: str, doc_id: str) -> bool:
        with self._lock:
            store = self._read_collection(collection)
            if doc_id not in store:
                return False
            del store[doc_id]
            self._write_collection(collection, store)
            return True


class FirebaseStorage(StorageBackend):
    """
    Firebase Firestore storage backend using Firebase Admin SDK.
    Requires a valid service account credentials file.
    """

    def __init__(self, credentials_path: str, project_id: str = ""):
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not os.path.exists(credentials_path):
            raise FileNotFoundError(
                f"Firebase credentials file not found at: {credentials_path}"
            )

        if not firebase_admin._apps:
            cred = credentials.Certificate(credentials_path)
            options = {"projectId": project_id} if project_id else None
            firebase_admin.initialize_app(cred, options)

        self.db = firestore.client()

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        record = dict(data)
        record["id"] = doc_id
        self.db.collection(collection).document(doc_id).set(record)
        return record

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        snap = self.db.collection(collection).document(doc_id).get()
        if not snap.exists:
            return None
        doc = snap.to_dict() or {}
        doc["id"] = snap.id
        return doc

    def list_by_field(
        self, collection: str, field: str, value: Any
    ) -> List[Dict[str, Any]]:
        docs = self.db.collection(collection).where(field, "==", value).stream()
        results = []
        for snap in docs:
            d = snap.to_dict() or {}
            d["id"] = snap.id
            results.append(d)
        results.sort(key=lambda d: d.get("created_at", ""), reverse=True)
        return results

    def find_one(
        self, collection: str, field: str, value: Any
    ) -> Optional[Dict[str, Any]]:
        docs = self.db.collection(collection).where(field, "==", value).limit(1).stream()
        for snap in docs:
            d = snap.to_dict() or {}
            d["id"] = snap.id
            return d
        return None

    def update(
        self, collection: str, doc_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        ref = self.db.collection(collection).document(doc_id)
        snap = ref.get()
        if not snap.exists:
            return None
        ref.update(updates)
        merged = snap.to_dict() or {}
        merged.update(updates)
        merged["id"] = doc_id
        return merged

    def delete(self, collection: str, doc_id: str) -> bool:
        ref = self.db.collection(collection).document(doc_id)
        if not ref.get().exists:
            return False
        ref.delete()
        return True


class StorageService(StorageBackend):
    """
    Resilient storage facade:
    - Uses FirebaseStorage if configured and reachable.
    - Automatically uses LocalJSONStorage if Firebase is not configured.
    - Mirrors writes to LocalJSONStorage and falls back safely if Firebase
      experiences a temporary outage so data is never silently lost.
    """

    def __init__(
        self,
        data_folder: str,
        firebase_credentials_path: str = "",
        firebase_project_id: str = "",
    ):
        self.local = LocalJSONStorage(data_folder=data_folder)
        self.firebase: Optional[FirebaseStorage] = None
        self.mode = "local_json"
        self.firebase_error: Optional[str] = None

        if firebase_credentials_path:
            try:
                self.firebase = FirebaseStorage(
                    credentials_path=firebase_credentials_path,
                    project_id=firebase_project_id,
                )
                self.mode = "firebase"
                logger.info("Connected to Firebase Firestore storage.")
            except Exception as exc:
                self.firebase = None
                self.mode = "local_json"
                self.firebase_error = str(exc)
                logger.warning(
                    "Firebase initialization failed (%s). Falling back to Local JSON Storage.",
                    exc,
                )
        else:
            logger.info("Firebase credentials not set. Using Local JSON Storage.")

    def status(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "firebase_configured": bool(self.firebase is not None),
            "fallback_active": self.firebase is None,
            "firebase_error": self.firebase_error,
        }

    def insert(self, collection: str, doc_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        # Always persist locally as a safety mirror so no data is ever lost
        local_record = self.local.insert(collection, doc_id, data)
        if self.firebase is not None:
            try:
                return self.firebase.insert(collection, doc_id, data)
            except Exception as exc:
                logger.warning(
                    "Firebase insert failed (%s); preserved in local JSON fallback.", exc
                )
        return local_record

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        if self.firebase is not None:
            try:
                doc = self.firebase.get(collection, doc_id)
                if doc is not None:
                    return doc
            except Exception as exc:
                logger.warning("Firebase get failed (%s); reading local fallback.", exc)
        return self.local.get(collection, doc_id)

    def list_by_field(
        self, collection: str, field: str, value: Any
    ) -> List[Dict[str, Any]]:
        if self.firebase is not None:
            try:
                fb_items = self.firebase.list_by_field(collection, field, value)
                # Merge any local-only records created during temporary Firebase outages
                local_items = self.local.list_by_field(collection, field, value)
                by_id = {item["id"]: item for item in local_items}
                for item in fb_items:
                    by_id[item["id"]] = item
                merged = list(by_id.values())
                merged.sort(key=lambda d: d.get("created_at", ""), reverse=True)
                return merged
            except Exception as exc:
                logger.warning(
                    "Firebase list failed (%s); reading local fallback.", exc
                )
        return self.local.list_by_field(collection, field, value)

    def find_one(
        self, collection: str, field: str, value: Any
    ) -> Optional[Dict[str, Any]]:
        if self.firebase is not None:
            try:
                doc = self.firebase.find_one(collection, field, value)
                if doc is not None:
                    return doc
            except Exception as exc:
                logger.warning(
                    "Firebase find_one failed (%s); reading local fallback.", exc
                )
        return self.local.find_one(collection, field, value)

    def update(
        self, collection: str, doc_id: str, updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        local_updated = self.local.update(collection, doc_id, updates)
        if self.firebase is not None:
            try:
                fb_updated = self.firebase.update(collection, doc_id, updates)
                if fb_updated is not None:
                    return fb_updated
            except Exception as exc:
                logger.warning(
                    "Firebase update failed (%s); updated local fallback.", exc
                )
        return local_updated

    def delete(self, collection: str, doc_id: str) -> bool:
        local_deleted = self.local.delete(collection, doc_id)
        fb_deleted = False
        if self.firebase is not None:
            try:
                fb_deleted = self.firebase.delete(collection, doc_id)
            except Exception as exc:
                logger.warning("Firebase delete failed (%s).", exc)
        return local_deleted or fb_deleted
