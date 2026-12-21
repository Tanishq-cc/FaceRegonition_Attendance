# Architecture and Feature Summary

- **UI:** React student portal and admin dashboard.
- **API:** Django REST Framework endpoints for registration, authentication,
  attendance, reporting, analytics, and exports.
- **Persistence:** MongoDB Atlas via PyMongo; no runtime SQL database.
- **Admin auth:** Short-lived signed bearer tokens and MongoDB admin documents.
- **Face recognition:** OpenCV, `face_recognition`, dlib, and stored binary
  encodings.
- **Legacy migration:** Optional standalone MySQL-to-MongoDB import utility.

The local setup and test commands are in the [README](./README.md); deployment
and data-transfer instructions are in the
[production guide](./PRODUCTION_DEPLOYMENT_GUIDE.md).
