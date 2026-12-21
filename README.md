# AI Face Recognition Attendance System

Full-stack attendance tracking with a React frontend and Django REST API.
Student face encodings, admin accounts, attendance, and verification codes
are stored in MongoDB; OpenCV and `face_recognition` provide face matching.

## Features

- Student registration with email verification and face-photo encoding
- Student/admin login and password reset
- Browser webcam attendance marking with one record per student per day
- Admin student management, statistics, attendance reports, and exports
- MongoDB-backed API with bearer-token authentication for administrators

## Stack

- React, Axios
- Django 5, Django REST Framework, PyMongo
- MongoDB Atlas (recommended for deployment)
- OpenCV, `face_recognition`, dlib, NumPy

## Quick start

1. Copy `backend/.env.example` to `backend/.env` and configure `MONGODB_URI`
   and `MONGODB_NAME`.
2. Install and start the backend:

   ```bash
   cd backend
   python -m pip install -r requirements.txt
   python manage.py check
   python manage.py runserver
   ```

3. In another terminal, start the frontend:

   ```bash
   cd frontend
   npm install
   npm start
   ```

4. Create an admin account from the backend directory:

   ```bash
   python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
   ```

   The command securely prompts for the password.

There are no Django SQL migrations or SQL services in the runtime app. The
optional MySQL dependency is isolated to the one-time transfer utility under
[`migration-tools/`](./migration-tools/).

## Existing MySQL data

If existing records need to be retained, use the dry-run then apply steps in
[`PRODUCTION_DEPLOYMENT_GUIDE.md`](./PRODUCTION_DEPLOYMENT_GUIDE.md). The
importer preserves student/admin IDs, password hashes, attendance, and face
encodings; uploaded image files need to be copied separately.

## Deployment

For Vercel-only deployment without Docker, create a separate Vercel project
with its Root Directory set to `backend`, then point the existing frontend
project at its API URL. See the
[Vercel backend deployment guide](./VERCEL_BACKEND_DEPLOYMENT.md). For
Render deployment or the one-time MySQL import, see the
[production guide](./PRODUCTION_DEPLOYMENT_GUIDE.md).

## Tests

```bash
cd backend
python -m pip install -r requirements-test.txt
python manage.py test students.tests

cd ../frontend
npm test -- --watchAll=false --runInBand
```
