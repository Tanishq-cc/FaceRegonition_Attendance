import argparse
import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from pymongo import MongoClient


BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
load_dotenv(BACKEND_DIR / ".env")


def _env(primary, legacy=None):
    value = os.getenv(primary)
    if value:
        return value
    return os.getenv(legacy) if legacy else None


def _rows(cursor, query):
    cursor.execute(query)
    return cursor.fetchall()


def _normal_key(value):
    return (value or "").strip().casefold()


def _datetime(value):
    return value


def _mongo_documents(sql_connection):
    cursor = sql_connection.cursor(dictionary=True)
    try:
        students = _rows(cursor, "SELECT * FROM students")
        face_encodings = _rows(cursor, "SELECT * FROM face_encodings")
        attendance = _rows(cursor, "SELECT * FROM attendance")
        admins = _rows(
            cursor,
            "SELECT id, username, password, email, first_name, is_active, "
            "is_staff, is_superuser, date_joined, last_login "
            "FROM auth_user WHERE is_staff = 1",
        )
        try:
            signup_codes = _rows(
                cursor,
                "SELECT account_type, email_hash, encoded_code, created_at, "
                "expires_at, attempts FROM students_signupverificationcode "
                "WHERE expires_at > UTC_TIMESTAMP()",
            )
        except mysql.connector.Error as exc:
            if exc.errno != 1146:
                raise
            signup_codes = []
    finally:
        cursor.close()

    return {
        "students": [
            {
                "_id": row["id"],
                "username": row["username"],
                "username_key": _normal_key(row["username"]),
                "password": row["password"],
                "name": row["name"],
                "email": row["email"],
                "email_key": _normal_key(row["email"]),
                "face_image": row.get("face_image"),
                "face_encoding": row.get("face_encoding"),
                "created_at": _datetime(row["created_at"]),
                "updated_at": _datetime(row.get("updated_at") or row["created_at"]),
                "is_active": row.get("is_active", True),
                "last_login": _datetime(row.get("last_login")),
            }
            for row in students
        ],
        "face_encodings": [
            {
                "_id": row["student_id"],
                "student_id": row["student_id"],
                "encoding": bytes(row["encoding"]),
            }
            for row in face_encodings
        ],
        "attendance": [
            {
                "_id": row["id"],
                "student_id": row["student_id"],
                "date": row["date"].isoformat(),
                "time": row["time"].strftime("%H:%M:%S"),
                "status": row["status"],
                "confidence": float(row["confidence"]),
            }
            for row in attendance
        ],
        "admin_users": [
            {
                "_id": row["id"],
                "username": row["username"],
                "username_key": _normal_key(row["username"]),
                "password": row["password"],
                "email": row.get("email") or "",
                "name": row.get("first_name") or "",
                "is_active": bool(row["is_active"]),
                "is_staff": bool(row["is_staff"]),
                "is_superuser": bool(row["is_superuser"]),
                "date_joined": _datetime(row["date_joined"]),
                "last_login": _datetime(row.get("last_login")),
                **(
                    {"email_key": _normal_key(row["email"])}
                    if row.get("email")
                    else {}
                ),
            }
            for row in admins
        ],
        "verification_codes": [
            {
                "_id": f"signup:{row['account_type']}:{row['email_hash']}",
                "account_type": row["account_type"],
                "encoded_code": row["encoded_code"],
                "created_at": _datetime(row["created_at"]),
                "expires_at": _datetime(row["expires_at"]),
                "attempts": row["attempts"],
            }
            for row in signup_codes
        ],
    }


def _write_documents(database, collections):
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

    for collection_name, documents in collections.items():
        collection = database[collection_name]
        for document in documents:
            collection.replace_one(
                {"_id": document["_id"]},
                document,
                upsert=True,
            )

    for collection_name in ("students", "admin_users", "attendance"):
        documents = collections[collection_name]
        maximum = max((document["_id"] for document in documents), default=0)
        database.counters.update_one(
            {"_id": collection_name},
            {"$max": {"value": maximum}},
            upsert=True,
        )


def main():
    parser = argparse.ArgumentParser(
        description="Import legacy MySQL attendance data into MongoDB."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the imported records. Without this flag the command is a dry run.",
    )
    args = parser.parse_args()

    mysql_config = {
        "host": _env("LEGACY_DB_HOST", "DB_HOST"),
        "port": int(_env("LEGACY_DB_PORT", "DB_PORT") or "3306"),
        "user": _env("LEGACY_DB_USER", "DB_USER"),
        "password": _env("LEGACY_DB_PASSWORD", "DB_PASSWORD"),
        "database": _env("LEGACY_DB_NAME", "DB_NAME"),
    }
    missing = [key for key, value in mysql_config.items() if not value]
    mongo_uri = os.getenv("MONGODB_URI")
    if missing or not mongo_uri:
        missing_names = [f"LEGACY_{key.upper()}" for key in missing]
        if not mongo_uri:
            missing_names.append("MONGODB_URI")
        parser.error("Missing required environment values: " + ", ".join(missing_names))

    sql_connection = mysql.connector.connect(**mysql_config)
    mongo_client = MongoClient(mongo_uri, tz_aware=True)
    try:
        database_name = os.getenv("MONGODB_NAME", "face_attendance")
        database = mongo_client[database_name]
        collections = _mongo_documents(sql_connection)
        counts = {
            name: len(documents)
            for name, documents in collections.items()
        }
        if args.apply:
            _write_documents(database, collections)
            print("MongoDB import completed.")
        else:
            print("Dry run only. Re-run with --apply to import these records.")
        for collection_name, count in counts.items():
            print(f"{collection_name}: {count}")
    finally:
        sql_connection.close()
        mongo_client.close()


if __name__ == "__main__":
    main()
