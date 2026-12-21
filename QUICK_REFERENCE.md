# Quick Reference

## Database

Runtime persistence: MongoDB. Configure `MONGODB_URI` and `MONGODB_NAME` in
`backend/.env` locally and in the backend hosting project's environment.
Keep the URI out of source control and frontend configuration.

## Backend

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py check
python manage.py runserver
```

Create a MongoDB admin account:

```bash
python manage.py create_admin --username admin --email admin@example.com --name "System Admin"
```

## Frontend

```bash
cd frontend
npm install
npm start
```

For Vercel, set `REACT_APP_API_URL=https://<backend-project>.vercel.app/api/`
in the frontend project's environment variables, then redeploy. See the
[Vercel backend guide](./VERCEL_BACKEND_DEPLOYMENT.md).

## Tests

```bash
cd backend
python -m pip install -r requirements-test.txt
python manage.py test students.tests

cd ../frontend
npm test -- --watchAll=false --runInBand
```

## Legacy database transfer

MySQL is only used by the optional one-time importer:

```bash
cd migration-tools
python -m pip install -r requirements.txt
python import_mysql_to_mongodb.py
python import_mysql_to_mongodb.py --apply
```

The no-flag invocation is read-only. See the
[production guide](./PRODUCTION_DEPLOYMENT_GUIDE.md) for the full import and
deployment procedure.
