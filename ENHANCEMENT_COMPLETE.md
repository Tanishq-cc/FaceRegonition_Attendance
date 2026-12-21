# Current Architecture Summary

The application backend now uses MongoDB through PyMongo instead of Django's
SQL ORM. Student/admin accounts, face encodings, attendance, and verification
codes are MongoDB documents. Admin API access uses signed bearer tokens.

The React admin dashboard, face registration/recognition, reports, analytics,
and data export remain part of the application. Django's built-in SQL admin
site and SQL migration workflow are not enabled.

See the [README](./README.md) for local setup and the
[production guide](./PRODUCTION_DEPLOYMENT_GUIDE.md) for Render, Atlas, and
the optional legacy-data import.
