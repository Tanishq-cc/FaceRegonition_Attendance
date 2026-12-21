# Deploy the Django API on Vercel without Docker

The React frontend and Django API are separate Vercel projects from the same
Git repository. The frontend stays on its current project. Vercel's native
Python runtime runs the Django WSGI application; no Docker image or Gunicorn
start command is used.

## Deploy the backend project

1. In Vercel, import this repository as a **new project**.
2. Set **Root Directory** to `backend`.
3. Use Vercel's Django/Python framework detection. Do not select Docker and
   do not configure a Start Command.
4. Keep `backend/.python-version` and `backend/vercel.json`; they select
   Python 3.12 and configure the Django WSGI function.
5. Add the environment variables below to the backend project for Production.
   Add them to Preview too if you want preview deployments to use the API.

| Variable | Value |
|---|---|
| `MONGODB_URI` | MongoDB Atlas connection URI (secret) |
| `MONGODB_NAME` | `face_attendance`, or your chosen Atlas database |
| `SECRET_KEY` | A new, private Django secret |
| `DEBUG` | `False` |
| `CORS_ALLOWED_ORIGINS` | `https://faceregonitionattendance-ck8l.vercel.app` |
| `CSRF_TRUSTED_ORIGINS` | `https://faceregonitionattendance-ck8l.vercel.app` |
| `CLOUDINARY_URL` | Cloudinary URL from its console (secret) |
| `EMAIL_HOST_USER` | SMTP account for signup/reset email |
| `EMAIL_HOST_PASSWORD` | SMTP app password (secret) |
| `DEFAULT_FROM_EMAIL` | Verified sender address |

Use the MongoDB Atlas database where production accounts are stored. Configure
Atlas Network Access so the Vercel function can connect. Vercel deployment
hostnames are added to Django's `ALLOWED_HOSTS` automatically.

Do not put `MONGODB_URI`, `CLOUDINARY_URL`, `SECRET_KEY`, or SMTP credentials
in the frontend project, source code, or chat.

Vercel's function filesystem is temporary. Face photos are processed from
`/tmp` and stored in Cloudinary as authenticated assets; their encodings and
Cloudinary references are saved in MongoDB. Configure Cloudinary before using
student registration or face-photo uploads.

## Point the frontend to the backend

After the backend deploys, copy its public production URL. In the existing
frontend Vercel project's **Settings → Environment Variables**, set
`REACT_APP_API_URL` to:

```ini
REACT_APP_API_URL=https://<backend-project>.vercel.app/api/
```

Use the backend project's URL, not the frontend URL, and include only one
`https://`. The previously deployed frontend bundle was calling the malformed
URL `https://https://faceregonitionattendance-ck8l.vercel.app/api/`, which
cannot reach Django. Save the corrected variable and redeploy the frontend;
React embeds this value at build time.

## Create the production admin account

Create the admin in the same Atlas database configured in the backend Vercel
project. Set `MONGODB_URI` and `MONGODB_NAME` in the ignored `backend/.env`
file to that Atlas database, then run locally from `backend/`:

```bash
source venv/bin/activate
python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
```

The password is entered through a hidden prompt. This command connects to the
database selected by the local environment file; it does not create an
account in a separate Vercel database.

## Verify

- Open `https://<backend-project>.vercel.app/` or `/health/`; expect
  `{"status":"ok"}` when the function can reach Atlas.
- Check the backend Vercel function logs if this returns an error or times out.
- Sign in from the frontend using the admin username or email and password.

Vercel serves collected static files from its CDN. Existing local face photos
are not automatically transferred to Cloudinary.
The backend sends logs to Vercel's function console because its deployed
filesystem is read-only; view them in the deployment's Runtime Logs.

## Runtime limitations

Vercel Python Functions have a 500 MB standard uncompressed bundle limit and
plan-dependent memory and execution limits. This API includes OpenCV,
`face_recognition`, dlib, and face-model data. If deployment fails during
dependency installation, dlib compilation, or bundle-size checks, use the
specific Vercel build error to diagnose it; do not remove face-recognition
dependencies because that would break face attendance.