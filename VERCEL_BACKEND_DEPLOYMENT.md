# Deploy the Django API on Vercel (without Docker)

The React frontend and Django API run as separate Vercel projects, both from
this repository. The frontend remains in the existing project. Vercel's
native Python runtime detects Django from `manage.py` and loads the WSGI app;
it does not run Gunicorn or the Dockerfile.

## 1. Create the backend Vercel project

1. In Vercel, import the same Git repository as a **new project**.
2. Set **Root Directory** to `backend`.
3. Use Vercel's Django/Python framework detection. Do not select Docker and
   do not set a Start Command.
4. Keep the checked-in [`backend/.python-version`](./backend/.python-version)
   and [`backend/vercel.json`](./backend/vercel.json). The Python function
   entrypoint is `attendance_system/wsgi.py`.
5. Enable Vercel system environment variables so Django can allow the
   deployment hostnames automatically.

The API uses MongoDB Atlas and Cloudinary; Vercel's function filesystem is
temporary. Face photos are processed from `/tmp`, then uploaded to Cloudinary
as authenticated assets. The face encodings and Cloudinary asset IDs are
stored in MongoDB.

## 2. Add backend environment variables

In the backend Vercel project, add these values for **Production, Preview, and
Development** as appropriate:

| Variable | Value |
|---|---|
| `MONGODB_URI` | MongoDB Atlas connection URI (secret) |
| `MONGODB_NAME` | `face_attendance`; `MONGODB_DATABASE` is also accepted |
| `SECRET_KEY` | A new, private Django secret |
| `DEBUG` | `False` |
| `CORS_ALLOWED_ORIGINS` | `https://faceregonitionattendance-ck8l.vercel.app` |
| `CSRF_TRUSTED_ORIGINS` | `https://faceregonitionattendance-ck8l.vercel.app` |
| `CLOUDINARY_URL` | Cloudinary API URL from Cloudinary Console (secret) |
| `EMAIL_HOST_USER` | SMTP account used for verification and reset emails |
| `EMAIL_HOST_PASSWORD` | SMTP app password (secret) |
| `DEFAULT_FROM_EMAIL` | Verified sender address |

Use the MongoDB Atlas database where the production accounts should live.
Configure Atlas network access for the Vercel functions. Vercel deployment
hostnames are automatically added to Django's `ALLOWED_HOSTS`.

Do not put `MONGODB_URI`, `CLOUDINARY_URL`, `SECRET_KEY`, or SMTP credentials
in the frontend project, source code, or chat.

## 3. Point the existing frontend at the backend

After the backend project deploys, copy its public production URL. In the
existing frontend Vercel project, set:

```ini
REACT_APP_API_URL=https://<backend-project>.vercel.app/api/
```

Do not use the frontend's Vercel URL here, and include only one `https://`.
The currently deployed frontend bundle was found calling
`https://https://faceregonitionattendance-ck8l.vercel.app/api/`, which is
malformed and cannot reach Django. Save the corrected environment variable
and redeploy the frontend.

## 4. Create the production admin account

The admin must be written to the same Atlas database configured in the
backend Vercel project. Set the Atlas URI and database name in the ignored
`backend/.env` file, then run locally from `backend/`:

```bash
source venv/bin/activate
python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
```

The password is entered through a hidden prompt. This command connects to the
database selected by `MONGODB_URI` and `MONGODB_NAME`/`MONGODB_DATABASE`; it
does not create an account in a separate Vercel database.

## 5. Verify the deployment

- Open `https://<backend-project>.vercel.app/health/`; expect
  `{"status":"ok"}` when Atlas is reachable.
- Check the backend Vercel function logs if this returns an error or times out.
- Sign in from the existing frontend using the admin username or email and
  password.

Static files are collected and served by Vercel. Face images are kept in
Cloudinary, not on the temporary function disk. Existing files in a local
`backend/media/` folder are not automatically copied to Cloudinary.

## Vercel runtime constraints

Vercel's Python Functions have a 500 MB standard uncompressed bundle limit
and plan-dependent memory and execution limits. This API includes OpenCV,
`face_recognition`, dlib, and its face-model data. The Vercel deployment
build must succeed with those dependencies; this repository cannot validate
the user's Vercel build environment or account limits. If the build reports
a dlib compilation, memory, or bundle-size failure, inspect that exact
Vercel build error before changing or removing face-recognition dependencies.
