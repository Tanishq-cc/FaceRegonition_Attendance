# Quick Start

## 1. Configure MongoDB

Copy the backend environment template and set a local MongoDB or Atlas URI:

```bash
cd backend
cp .env.example .env
```

In `backend/.env`, configure `MONGODB_URI` and `MONGODB_NAME`. Keep the URI
private.

## 2. Run the Django API

```bash
python -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

## 3. Run the React app

In another terminal:

```bash
cd frontend
npm install
npm start
```

Local API calls default to the current browser host on port 8000.

## 4. Create an admin account

From `backend/`, run:

```bash
python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
```

The password is entered using a hidden prompt. There is no Django
`createsuperuser` or SQL migration step.

For production, Atlas allowlisting, Vercel configuration, and importing
existing MySQL data, see the
[production guide](./PRODUCTION_DEPLOYMENT_GUIDE.md).
