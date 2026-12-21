# MongoDB Collections

The running application stores its data in MongoDB through PyMongo. It does
not use Django models, SQL tables, SQL migrations, or a SQL database service.
Collection indexes are created when the application first connects.

## `students`

Documents use the original numeric student ID as `_id`.

| Field | Description |
|---|---|
| `_id` | Numeric student ID, retained for existing API routes |
| `username`, `username_key` | Display username and normalized unique lookup key |
| `password` | Django-compatible encoded password hash |
| `name`, `email`, `email_key` | Student profile fields |
| `face_image` | Relative path in the media storage, or `null` |
| `face_encoding` | Optional legacy serialized value |
| `created_at`, `updated_at`, `last_login` | Timestamps |
| `is_active` | Whether the student account can log in |

Unique indexes protect usernames and emails. `username_key` and `email_key`
are normalized with Unicode case-folding.

## `admin_users`

Documents use the original numeric Django admin user ID as `_id`, allowing
the importer to retain IDs and encoded password hashes.

| Field | Description |
|---|---|
| `_id` | Numeric admin ID |
| `username`, `username_key` | Admin username and normalized lookup key |
| `password` | Django-compatible encoded password hash |
| `name`, `email`, `email_key` | Admin profile fields |
| `is_active`, `is_staff`, `is_superuser` | Admin access flags |
| `date_joined`, `last_login` | Timestamps |

Only staff accounts are imported from the legacy `auth_user` table. Admin
authentication uses signed bearer tokens; Django session storage is not used.

## `face_encodings`

One document per student, keyed by the student ID:

```json
{
  "_id": 12,
  "student_id": 12,
  "encoding": "<binary 128-value face encoding>"
}
```

## `attendance`

One record per student per day. A unique compound index on `(student_id,
date)` prevents duplicate daily attendance. Dates and times are stored as
ISO-formatted strings for stable sorting and filtering.

```json
{
  "_id": 94,
  "student_id": 12,
  "date": "2026-12-21",
  "time": "09:30:00",
  "status": "Present",
  "confidence": 96.4
}
```

## `verification_codes` and `counters`

`verification_codes` stores hashed signup/reset codes, attempt counts, and
expiry timestamps. A TTL index removes expired records. `counters` atomically
allocates numeric IDs for new student, admin, and attendance documents.

## Legacy MySQL import

The isolated importer in
[`migration-tools/import_mysql_to_mongodb.py`](./migration-tools/import_mysql_to_mongodb.py)
copies student, staff admin, face encoding, attendance, and unexpired signup
verification data from the old MySQL schema. It does not import images; copy
the old media files separately while preserving their relative paths. See
the [deployment guide](./PRODUCTION_DEPLOYMENT_GUIDE.md) for the dry-run and
apply commands.
