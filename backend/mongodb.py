import threading

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from pymongo import MongoClient, ReturnDocument


_lock = threading.Lock()
_client = None
_database = None
_indexes_ready = False


def _ensure_indexes(database):
    database.students.create_index("username_key", unique=True)
    database.students.create_index("email_key", unique=True)
    database.students.create_index([("created_at", -1)])
    database.admin_users.create_index("username_key", unique=True)
    database.admin_users.create_index("email_key", unique=True, sparse=True)
    database.face_encodings.create_index("student_id", unique=True)
    database.attendance.create_index(
        [("student_id", 1), ("date", 1)],
        unique=True,
    )
    database.attendance.create_index([("date", -1), ("time", -1)])
    database.verification_codes.create_index(
        "expires_at",
        expireAfterSeconds=0,
    )


def get_database():
    global _client, _database, _indexes_ready

    if _database is not None and _indexes_ready:
        return _database

    with _lock:
        if _database is None:
            uri = getattr(settings, "MONGODB_URI", "")
            if not uri:
                raise ImproperlyConfigured("MONGODB_URI must be configured.")
            _client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
            _database = _client[settings.MONGODB_NAME]

        if not _indexes_ready:
            _ensure_indexes(_database)
            _indexes_ready = True

    return _database


def next_id(sequence_name):
    result = get_database().counters.find_one_and_update(
        {"_id": sequence_name},
        {"$inc": {"value": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return result["value"]


def ping_database():
    get_database().command("ping")


def configure_database_for_tests(database):
    global _client, _database, _indexes_ready
    with _lock:
        if _client is not None:
            _client.close()
        _client = None
        _database = database
        _indexes_ready = False
        _ensure_indexes(_database)
        _indexes_ready = True


def close_database():
    global _client, _database, _indexes_ready
    with _lock:
        if _client is not None:
            _client.close()
        _client = None
        _database = None
        _indexes_ready = False
