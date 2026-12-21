# Project Overview

The current application is a React + Django REST system backed by MongoDB.
MongoDB stores student/admin accounts, face encodings, attendance records,
and verification codes. Admin API access uses short-lived bearer tokens.

The app retains face registration, face-based attendance, student management,
analytics, and attendance export functionality. Django's SQL ORM and its
built-in admin site are not used by the runtime application.

Start with the main [README](./README.md) for local setup, or use the
[production deployment guide](./PRODUCTION_DEPLOYMENT_GUIDE.md) for Render,
Vercel, MongoDB Atlas, and legacy MySQL data import.
