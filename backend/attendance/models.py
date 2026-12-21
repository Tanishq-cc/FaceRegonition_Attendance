from django.utils import timezone

from mongodb import get_database, next_id


def save_face_encoding(student_id, encoding):
    database = get_database()
    database.face_encodings.replace_one(
        {"student_id": int(student_id)},
        {
            "_id": int(student_id),
            "student_id": int(student_id),
            "encoding": bytes(encoding),
        },
        upsert=True,
    )


def get_face_encoding(student_id):
    return get_database().face_encodings.find_one(
        {"student_id": int(student_id)}
    )


def create_attendance(student_id, status, confidence, now=None):
    now = now or timezone.localtime()
    database = get_database()
    record = {
        "_id": next_id("attendance"),
        "student_id": int(student_id),
        "date": now.date().isoformat(),
        "time": now.time().replace(tzinfo=None).isoformat(timespec="seconds"),
        "status": status,
        "confidence": float(confidence),
    }
    database.attendance.insert_one(record)
    return record


def attendance_for_student(student_id, descending=True):
    direction = -1 if descending else 1
    return list(
        get_database()
        .attendance.find({"student_id": int(student_id)})
        .sort([("date", direction), ("time", direction)])
    )


def attendance_records(filters=None, descending=True):
    direction = -1 if descending else 1
    return list(
        get_database()
        .attendance.find(filters or {})
        .sort([("date", direction), ("time", direction)])
    )


def attendance_exists_for_date(student_id, date_string):
    return get_database().attendance.find_one(
        {"student_id": int(student_id), "date": date_string},
        {"_id": 1},
    ) is not None
