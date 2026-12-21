# Setup Guide

The application backend now stores runtime data in MongoDB. Configure a
MongoDB Atlas connection string (or a local MongoDB server) in
`backend/.env`; never commit or share the URI.

## Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set `MONGODB_URI` and `MONGODB_NAME` in `.env`, then run:

```bash
python manage.py check
python manage.py runserver
```

There are no Django SQL migrations. MongoDB collections and indexes are
created on first database use.

To create an administrator, run this from the backend directory. The command
prompts for the password without echoing it:

```bash
python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
```

The React admin dashboard is the management interface; Django's built-in
`/admin/` site is not enabled.

## Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm start
```

Local development defaults to the current browser host on port 8000. For a
deployed frontend, set `REACT_APP_API_URL` to the public Django API base URL
and redeploy.

## Import old data

If existing records still live in MySQL, use the isolated transfer utility
after configuring `LEGACY_DB_*` and `MONGODB_URI` in `backend/.env`:

```bash
cd migration-tools
python -m pip install -r requirements.txt
python import_mysql_to_mongodb.py
python import_mysql_to_mongodb.py --apply
```

The first command is a dry run. The one-time MySQL connector is only used by
this importer; it is not part of the backend's runtime requirements. Uploaded
face image files must be copied separately to the configured media storage.

For Vercel-only deployment without Docker, follow the
[Vercel backend deployment guide](./VERCEL_BACKEND_DEPLOYMENT.md). For Render
and Atlas setup, follow the
[production deployment guide](./PRODUCTION_DEPLOYMENT_GUIDE.md).
