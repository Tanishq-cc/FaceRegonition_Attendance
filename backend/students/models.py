from django.contrib.auth.hashers import check_password, make_password
from django.utils import timezone
from pymongo.errors import DuplicateKeyError
from pymongo import ReturnDocument

from mongodb import get_database, next_id


class AccountAlreadyExists(Exception):
    pass


def _key(value):
    return value.strip().casefold()


def find_student_by_id(student_id):
    try:
        student_id = int(student_id)
    except (TypeError, ValueError):
        return None
    return get_database().students.find_one({"_id": student_id})


def find_student_by_username(username):
    return get_database().students.find_one({"username_key": _key(username)})


def student_exists(username=None, email=None):
    query = []
    if username:
        query.append({"username_key": _key(username)})
    if email:
        query.append({"email_key": _key(email)})
    if not query:
        return False
    return get_database().students.find_one({"$or": query}, {"_id": 1}) is not None


def create_student(
    username,
    password,
    name,
    email,
    face_image=None,
    face_encoding=None,
):
    now = timezone.now()
    student = {
        "_id": next_id("students"),
        "username": username.strip(),
        "username_key": _key(username),
        "password": make_password(password),
        "name": name.strip(),
        "email": email.strip(),
        "face_image": face_image,
        "face_encoding": face_encoding,
        "created_at": now,
        "updated_at": now,
        "is_active": True,
        "last_login": None,
    }
    if email.strip():
        student["email_key"] = _key(email)
    try:
        get_database().students.insert_one(student)
    except DuplicateKeyError as exc:
        raise AccountAlreadyExists from exc
    return student


def student_password_matches(student, raw_password):
    return bool(
        student
        and student.get("is_active", True)
        and check_password(raw_password, student["password"])
    )


def update_student_password(student_id, raw_password):
    return get_database().students.update_one(
        {"_id": int(student_id)},
        {
            "$set": {
                "password": make_password(raw_password),
                "updated_at": timezone.now(),
            }
        },
    ).matched_count == 1


def update_student_last_login(student_id):
    get_database().students.update_one(
        {"_id": int(student_id)},
        {"$set": {"last_login": timezone.now(), "updated_at": timezone.now()}},
    )


def list_students(sort_by="created_at", descending=True):
    direction = -1 if descending else 1
    return list(get_database().students.find().sort(sort_by, direction))


def delete_student(student_id):
    database = get_database()
    student = database.students.find_one_and_delete({"_id": int(student_id)})
    if student:
        database.attendance.delete_many({"student_id": int(student_id)})
        database.face_encodings.delete_one({"student_id": int(student_id)})
    return student


def find_admin_by_id(admin_id):
    try:
        admin_id = int(admin_id)
    except (TypeError, ValueError):
        return None
    return get_database().admin_users.find_one({"_id": admin_id})


def find_admin_by_username(username):
    return get_database().admin_users.find_one({"username_key": _key(username)})


def find_admin_by_login(login):
    login_key = _key(login)
    return get_database().admin_users.find_one(
        {"$or": [{"username_key": login_key}, {"email_key": login_key}]}
    )


def admin_exists(username=None, email=None):
    query = []
    if username:
        query.append({"username_key": _key(username)})
    if email:
        query.append({"email_key": _key(email)})
    if not query:
        return False
    return (
        get_database().admin_users.find_one({"$or": query}, {"_id": 1})
        is not None
    )


def create_admin(
    username,
    name,
    email,
    password,
    is_superuser=False,
    password_is_hashed=False,
):
    admin = {
        "_id": next_id("admin_users"),
        "username": username.strip(),
        "username_key": _key(username),
        "name": name.strip(),
        "email": email.strip(),
        "password": password if password_is_hashed else make_password(password),
        "is_active": True,
        "is_staff": True,
        "is_superuser": is_superuser,
        "date_joined": timezone.now(),
        "last_login": None,
    }
    if email.strip():
        admin["email_key"] = _key(email)
    try:
        get_database().admin_users.insert_one(admin)
    except DuplicateKeyError as exc:
        raise AccountAlreadyExists from exc
    return admin


def admin_password_matches(admin, raw_password):
    return bool(
        admin
        and admin.get("is_active", True)
        and admin.get("is_staff", False)
        and check_password(raw_password, admin["password"])
    )


def update_admin_password(admin_id, raw_password):
    return get_database().admin_users.update_one(
        {"_id": int(admin_id)},
        {"$set": {"password": make_password(raw_password)}},
    ).matched_count == 1


def save_verification_code(key, account_type, encoded_code, now, expires_at):
    get_database().verification_codes.replace_one(
        {"_id": key},
        {
            "_id": key,
            "account_type": account_type,
            "encoded_code": encoded_code,
            "created_at": now,
            "expires_at": expires_at,
            "attempts": 0,
        },
        upsert=True,
    )


def delete_verification_code(key):
    get_database().verification_codes.delete_one({"_id": key})


def check_verification_code(key, supplied_code, now, max_attempts=5):
    collection = get_database().verification_codes
    record = collection.find_one({"_id": key})
    if not record:
        return False
    if record["expires_at"] <= now or record["attempts"] >= max_attempts:
        collection.delete_one({"_id": key, "attempts": record["attempts"]})
        return False

    if not isinstance(supplied_code, str) or not check_password(
        supplied_code, record["encoded_code"]
    ):
        updated = collection.find_one_and_update(
            {
                "_id": key,
                "attempts": record["attempts"],
                "expires_at": {"$gt": now},
            },
            {"$inc": {"attempts": 1}},
            return_document=ReturnDocument.AFTER,
        )
        if updated and updated["attempts"] >= max_attempts:
            collection.delete_one(
                {"_id": key, "attempts": updated["attempts"]}
            )
        return False

    return collection.delete_one(
        {
            "_id": key,
            "attempts": record["attempts"],
            "encoded_code": record["encoded_code"],
            "expires_at": {"$gt": now},
        }
    ).deleted_count == 1
