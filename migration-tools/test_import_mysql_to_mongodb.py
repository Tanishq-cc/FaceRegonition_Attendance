from datetime import date, datetime, time, timezone
import unittest

import mongomock

from import_mysql_to_mongodb import _mongo_documents, _write_documents


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.query = None
        self.queries = []

    def execute(self, query):
        self.query = query
        self.queries.append(query)

    def fetchall(self):
        if "students_signupverificationcode" in self.query:
            return self.rows["verification_codes"]
        if "FROM auth_user" in self.query:
            return self.rows["admin_users"]
        if "FROM face_encodings" in self.query:
            return self.rows["face_encodings"]
        if "FROM attendance" in self.query:
            return self.rows["attendance"]
        if "FROM students" in self.query:
            return self.rows["students"]
        raise AssertionError(f"Unexpected query: {self.query}")

    def close(self):
        pass


class FakeConnection:
    def __init__(self, rows):
        self.fake_cursor = FakeCursor(rows)

    def cursor(self, dictionary=False):
        if not dictionary:
            raise AssertionError("Importer must request dictionary rows.")
        return self.fake_cursor


def source_rows():
    return {
        "students": [
            {
                "id": 17,
                "username": "student",
                "password": "pbkdf2_sha256$legacy-hash",
                "name": "Student Example",
                "email": "student@example.com",
                "face_image": "faces/student.png",
                "face_encoding": None,
                "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
                "updated_at": datetime(2026, 1, 2, tzinfo=timezone.utc),
                "is_active": True,
                "last_login": None,
            }
        ],
        "face_encodings": [
            {"student_id": 17, "encoding": b"encoded-face"},
        ],
        "attendance": [
            {
                "id": 23,
                "student_id": 17,
                "date": date(2026, 1, 2),
                "time": time(9, 30, 0),
                "status": "Present",
                "confidence": 98.5,
            }
        ],
        "admin_users": [
            {
                "id": 5,
                "username": "admin",
                "password": "pbkdf2_sha256$admin-hash",
                "email": "admin@example.com",
                "first_name": "Admin",
                "is_active": True,
                "is_staff": True,
                "is_superuser": True,
                "date_joined": datetime(2026, 1, 1, tzinfo=timezone.utc),
                "last_login": None,
            }
        ],
        "verification_codes": [
            {
                "account_type": "student",
                "email_hash": "hashed-email",
                "encoded_code": "pbkdf2_sha256$code-hash",
                "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
                "expires_at": datetime(2026, 1, 1, 0, 10, tzinfo=timezone.utc),
                "attempts": 0,
            }
        ],
    }


class MySQLMongoImportTests(unittest.TestCase):
    def test_source_rows_preserve_ids_hashes_and_encoding_data(self):
        connection = FakeConnection(source_rows())
        documents = _mongo_documents(connection)

        self.assertEqual(documents["students"][0]["_id"], 17)
        self.assertEqual(
            documents["students"][0]["password"],
            "pbkdf2_sha256$legacy-hash",
        )
        self.assertEqual(documents["face_encodings"][0]["encoding"], b"encoded-face")
        self.assertEqual(documents["attendance"][0]["date"], "2026-01-02")
        self.assertEqual(documents["admin_users"][0]["_id"], 5)
        self.assertIn(
            "WHERE expires_at > UTC_TIMESTAMP()",
            connection.fake_cursor.queries[-1],
        )

    def test_apply_is_repeatable_and_keeps_counters_above_imported_ids(self):
        database = mongomock.MongoClient().face_attendance
        documents = _mongo_documents(FakeConnection(source_rows()))

        _write_documents(database, documents)
        database.students.update_one({"_id": 17}, {"$set": {"name": "Changed"}})
        _write_documents(database, documents)

        self.assertEqual(database.students.count_documents({}), 1)
        self.assertEqual(
            database.students.find_one({"_id": 17})["name"],
            "Student Example",
        )
        self.assertEqual(database.counters.find_one({"_id": "students"})["value"], 17)
        self.assertEqual(
            database.counters.find_one({"_id": "attendance"})["value"],
            23,
        )


if __name__ == "__main__":
    unittest.main()
