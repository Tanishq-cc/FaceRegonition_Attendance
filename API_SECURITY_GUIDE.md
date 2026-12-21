# API Security Notes

## Admin authentication

Admin login issues an eight-hour HS256 bearer token. Protected API requests
must send:

```http
Authorization: Bearer <access-token>
```

The token is signed with Django's `SECRET_KEY`. Keep that key private and
rotate it if it is exposed. Admin accounts are stored in MongoDB; students
cannot access protected admin endpoints.

## Configuration

- Set `DEBUG=False` in production.
- Keep `SECRET_KEY`, `MONGODB_URI`, and SMTP credentials in hosting secrets,
  never in React/Vercel client-side environment variables.
- Restrict `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, and
  `CSRF_TRUSTED_ORIGINS` to the actual service and frontend origins.
- Use a dedicated MongoDB Atlas database user with only the required database
  privileges, and configure Atlas network access for the backend.
- Use HTTPS for deployed frontend and API traffic.

## Input and data handling

- API inputs are validated before persistence; database filters are passed to
  PyMongo as structured values rather than assembled query strings.
- Passwords and email verification/reset codes are hashed before storage.
- Face encodings remain in MongoDB as binary data. Uploaded face images remain
  in the configured media storage and should be access-controlled and backed
  up separately.
- MongoDB has unique indexes for account names/emails and one attendance
  record per student/date.

## Deployment and import

The optional MySQL connector is isolated to the one-time importer under
`migration-tools/`. The running application does not connect to SQL. Review
the [deployment guide](./PRODUCTION_DEPLOYMENT_GUIDE.md) before importing
legacy data or switching production traffic.
