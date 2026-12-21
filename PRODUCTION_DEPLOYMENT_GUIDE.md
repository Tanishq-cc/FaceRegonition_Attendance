# AI Face Recognition Attendance System - Production Deployment Guide

## 📋 Table of Contents

1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Prerequisites](#prerequisites)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [Deployment](#deployment)
7. [API Documentation](#api-documentation)
8. [Troubleshooting](#troubleshooting)
9. [Security Guidelines](#security-guidelines)

---

## Overview

The **AI Face Recognition Attendance System** is a full-stack, production-grade application that automates attendance tracking using facial recognition technology. It provides:

- **Face Recognition**: Automatic attendance marking via facial recognition
- **Admin Dashboard**: Full CRUD operations for student management
- **Real-time Monitoring**: Live attendance tracking and reporting
- **Secure Authentication**: Role-based access control (Student/Admin)
- **Professional UI**: Enterprise-grade user interface
- **RESTful API**: Well-documented API endpoints
- **Database Management**: MySQL backend with proper relationship modeling

**Technology Stack**:
- **Backend**: Django 5.0.1, Django REST Framework
- **Frontend**: React.js with professional UI components
- **Database**: MySQL
- **Face Recognition**: face_recognition library, OpenCV, NumPy
- **Deployment**: Render native Python runtime with an external managed MySQL database

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        Frontend (React)                      │
│  ┌──────────────┬─────────────────┬──────────────────────┐  │
│  │ Role Select  │ Student Portal   │ Admin Dashboard      │  │
│  ├──────────────┼─────────────────┼──────────────────────┤  │
│  │ - Login      │ - Attendance     │ - Student CRUD       │  │
│  │ - Registration│ - My Records     │ - Statistics         │  │
│  │              │ - Reports        │ - Monitoring         │  │
│  └──────────────┴─────────────────┴──────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                (RESTful API - JSON)
                           │
┌─────────────────────────────────────────────────────────────┐
│                    API Layer (Django)                        │
│  ┌────────────┬──────────────┬────────────┬──────────────┐  │
│  │ Students   │ Attendance   │ Users      │ Face Service │  │
│  ├────────────┼──────────────┼────────────┼──────────────┤  │
│  │ Register   │ Mark         │ Login      │ Capture      │  │
│  │ Login      │ Report       │ Dashboard  │ Recognition  │  │
│  │ Profile    │ History      │            │ Encoding     │  │
│  └────────────┴──────────────┴────────────┴──────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           │
                     Database (MySQL)
                           │
         ┌──────────────────┼──────────────────┐
         │                  │                  │
      Students           Attendance        Encoding
      (username, pwd)   (student, date)   (vectors)
```

### Database Schema

**Students Table**
```
- id (PK)
- username (UNIQUE)
- password (hashed)
- name
- email (UNIQUE)
- face_image (ImageField)
- face_encoding
- created_at
- updated_at
- is_active
- last_login
```

**Attendance Table**
```
- id (PK)
- student_id (FK → Students)
- attendance_date
- status (present/absent)
- confidence_score
- created_at
```

---

## Prerequisites

### System Requirements
- **Python**: 3.11.18 for the Render deployment
- **Node.js**: 14.0 or higher (for React frontend)
- **MySQL**: 5.7 or higher
- **RAM**: 4GB minimum
- **Storage**: 2GB minimum
- **OS**: Linux/macOS/Windows

Install the exact, platform-specific backend dependency set from
[`backend/requirements.txt`](./backend/requirements.txt). It keeps the desktop
OpenCV package for local development and selects headless OpenCV plus the
PyMySQL adapter on Linux; the MySQL schema and migrations remain unchanged.

---

## Installation

### Step 1: Clone Repository

```bash
git clone <repository-url>
cd AI_Face_Attendance_System
```

### Step 2: Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your configuration
```

### Step 3: Database Setup

```bash
# Create MySQL database
mysql -u root -p
CREATE DATABASE face_attendance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (admin)
python manage.py createsuperuser

# Create test students (optional)
python manage.py create_test_students
```

### Step 4: Frontend Setup

```bash
cd ../frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env
# Edit .env with your API URL

# Start development server
npm start
```

---

## Configuration

### Backend Configuration (.env)

```ini
# Local Django Settings
DEBUG=True
SECRET_KEY=your-local-development-key
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_ENGINE=django.db.backends.mysql
DB_NAME=face_attendance_db
DB_USER=root
DB_PASSWORD=your-secure-password
DB_HOST=localhost
DB_PORT=3306

# Local CORS / CSRF origins
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
CSRF_TRUSTED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000

# Face Recognition
FACE_ENCODING_MODEL=hog  # or 'cnn' for better accuracy
MIN_CONFIDENCE_THRESHOLD=0.6

# API Settings
API_RATE_LIMIT=100/hour
SESSION_TIMEOUT=3600
```

### Frontend Configuration (.env)

```ini
REACT_APP_API_URL=http://your-api-url:8000/api/
REACT_APP_ENVIRONMENT=production
REACT_APP_SESSION_TIMEOUT=3600000
REACT_APP_LOG_LEVEL=info
```

### Render Native Python API with Vercel Frontend

The root `render.yaml` deploys Django from `backend/` with Render's native
Python runtime; it does not use Docker. Pin the runtime to Python 3.11.18 to
match the tested local backend environment. The build installs the Python
requirements and collects Django static files. Render runs migrations before
deploying and starts Gunicorn on the platform-provided `$PORT`.

Render does not provision a managed MySQL database in this Blueprint. Use an
external managed MySQL service (for example Aiven or AWS RDS), and set the
prompted `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` values
on the Render service. If the provider requires a CA certificate, add
`DB_SSL_CA` as the certificate's path in the service environment. Do not use
`localhost` for the production database host.

The Blueprint uses a paid Render web service with a 1 GB persistent disk
mounted at `/var/data`; `MEDIA_ROOT` points there so uploaded face photos
survive deploys and restarts. WhiteNoise serves collected static files.
Update the Blueprint's `CORS_ALLOWED_ORIGINS` and `CSRF_TRUSTED_ORIGINS` values
if the Vercel URL changes. Set SMTP values in Render's environment to enable
email verification; use an email-provider App Password, never the mailbox
password.

After creating the Render service, set the following in the Vercel project
under **Settings → Environment Variables**, then redeploy:

```ini
REACT_APP_API_URL=https://<your-render-service>.onrender.com/api/
```

The production frontend throws a clear configuration error if
`REACT_APP_API_URL` is missing, rather than silently sending requests to the
Vercel host. Local development keeps using
`http://<current-local-host>:8000/api/` by default.

Admin login returns an eight-hour JWT access token for protected API requests,
so Vercel-to-Render authentication does not depend on third-party session
cookies. Session authentication remains enabled for local development and the
Django admin. Create the production admin in the Render Shell, which connects
to the production database:

```bash
python manage.py createsuperuser
```

Production student accounts are also separate from local accounts; register
them against the deployed API or migrate the data deliberately. The ignored
`backend/.env` only configures local runs and does not configure Render or
Vercel.

### Security Settings for Production

Production settings are read from the hosting environment. The Render
Blueprint sets `DEBUG=False`, a generated `SECRET_KEY`, the Vercel origins,
MySQL connection variables, and the media disk path. Admin API calls use
short-lived bearer tokens; do not put account credentials in frontend
environment variables.


---

## Deployment

### Option 1: Traditional Server (Ubuntu/Debian)

```bash
# 1. Update system
sudo apt update && sudo apt upgrade -y

# 2. Install dependencies
sudo apt install python3.10 python3.10-venv python3-pip nginx mysql-server git -y

# 3. Clone repository
cd /var/www
sudo git clone <repository-url>
sudo chown -R www-data:www-data AI_Face_Attendance_System

# 4. Setup backend
cd AI_Face_Attendance_System/backend
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput

# 5. Setup Gunicorn
pip install gunicorn
gunicorn attendance_system.wsgi:application --bind 0.0.0.0:8000 --workers 4

# 6. Setup Nginx reverse proxy
sudo nano /etc/nginx/sites-available/attendance-system
```

**Nginx Configuration**:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /media/ {
        alias /var/www/AI_Face_Attendance_System/backend/media/;
    }

    location /static/ {
        alias /var/www/AI_Face_Attendance_System/backend/static/;
    }

    location / {
        proxy_pass http://127.0.0.1:3000;
    }
}
```

### Option 2: Docker Deployment

```bash
# Build Docker images
docker-compose build

# Start services
docker-compose up -d

# Run migrations
docker-compose exec backend python manage.py migrate

# Create superuser
docker-compose exec backend python manage.py createsuperuser
```

---

## API Documentation

### Authentication Endpoints

#### Student Login
```
POST /api/students/login/
Content-Type: application/json

Request:
{
  "username": "student_001",
  "password": "password123"
}

Response:
{
  "id": 1,
  "student_id": 1,
  "username": "student_001",
  "name": "John Doe",
  "email": "john@example.com"
}
```

#### Admin Login
```
POST /api/students/admin/login/
Content-Type: application/json

Request:
{
  "username": "admin_user",
  "password": "admin_password"
}

Response:
{
  "id": 1,
  "username": "admin_user",
  "email": "admin@example.com",
  "is_staff": true,
  "is_superuser": true,
  "access": "<short-lived-jwt>"
}
```

### Student Management Endpoints

#### Get All Students (Admin Only)
```
GET /api/students/admin/students/
Authorization: Bearer <token>

Response:
{
  "success": true,
  "data": [
    {
      "id": 1,
      "username": "student_001",
      "name": "John Doe",
      "email": "john@example.com",
      "attendance_summary": {
        "total_records": 20,
        "present": 18,
        "absent": 2,
        "percentage": 90.0
      }
    }
  ]
}
```

#### Delete Student (Admin Only)
```
DELETE /api/students/admin/delete/<student_id>/
Authorization: Bearer <token>

Response:
{
  "success": true,
  "message": "Student deleted successfully"
}
```

#### Get Statistics (Admin Only)
```
GET /api/students/admin/statistics/
Authorization: Bearer <token>

Response:
{
  "success": true,
  "data": {
    "total_students": 100,
    "total_attendance_records": 2000,
    "present_count": 1900,
    "absent_count": 100,
    "average_attendance_percentage": 95.0
  }
}
```

### Attendance Endpoints

#### Mark Attendance
```
POST /api/attendance/mark/
Content-Type: application/json

Request:
{
  "student_id": 1,
  "image": "base64_encoded_image"
}

Response:
{
  "success": true,
  "attendance": {
    "id": 1,
    "student_id": 1,
    "date": "2024-01-30",
    "status": "present",
    "confidence_score": 0.95
  }
}
```

#### Get Attendance Report
```
GET /api/attendance/report/<student_id>/?start_date=2024-01-01&end_date=2024-01-31
Authorization: Bearer <token>

Response:
{
  "success": true,
  "data": {
    "student": {...},
    "records": [...]
  }
}
```

---

## Troubleshooting

### Issue: Face Recognition Not Working

**Solution**:
```bash
# Install face_recognition with proper dependencies
pip install --no-cache-dir face-recognition

# On macOS with M1/M2:
conda install -c conda-forge face-recognition
```

### Issue: Database Connection Error

**Solution**:
```bash
# Check MySQL is running
sudo service mysql status

# Reset MySQL password if needed
mysql -u root
ALTER USER 'root'@'localhost' IDENTIFIED BY 'new_password';
```

### Issue: CORS Errors

**Solution**:
- Update CORS_ALLOWED_ORIGINS in `.env`
- Clear browser cache
- Check frontend API_URL in `.env`

### Issue: Static Files Not Loading

**Solution**:
```bash
python manage.py collectstatic --noinput
# Verify STATIC_ROOT in settings
```

---

## Security Guidelines

### 1. Secret Key Management
- Generate a strong secret key: `python -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'`
- Never commit `.env` files to Git
- Use different keys for development and production

### 2. Password Security
- Enforce strong passwords (minimum 8 characters)
- Use HTTPS in production
- Implement rate limiting on login endpoints

### 3. Database Security
- Use strong database passwords
- Restrict database user permissions
- Regular database backups
- Enable MySQL SSL connections

### 4. CORS Configuration
- Whitelist only trusted domains
- Disallow wildcard origins in production
- Use environment-specific configurations

### 5. API Security
- Implement JWT tokens
- Use API rate limiting (enabled by default)
- Validate all input data
- Sanitize image uploads
- Log all API errors

### 6. File Upload Security
- Validate file types (images only)
- Limit file size (max 10MB)
- Scan uploaded files for malware
- Store files outside web root

---

## Support & Documentation

- **API Documentation**: `/api/docs/` (Swagger)
- **Admin Panel**: `/admin/`
- **GitHub Issues**: Report bugs and feature requests
- **Email Support**: your-project@example.com

---

## License

This project is licensed under the MIT License - see LICENSE file for details.

---

**Last Updated**: January 30, 2025  
**Version**: 1.0.0
