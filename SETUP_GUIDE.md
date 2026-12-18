# AI Face Recognition Attendance System - Complete Setup Guide

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 14+
- MySQL 5.7+
- Git

### Option 1: Docker (Recommended for Production)

```bash
# Clone repository
git clone <repository-url>
cd AI_Face_Attendance_System

# Create .env file
cp backend/.env.example .env
cp frontend/.env.example frontend/.env

# Edit .env with your configuration
nano .env

# Build and start services
docker-compose up --build

# Run migrations (in another terminal)
docker-compose exec backend python manage.py migrate

# Create superuser
docker-compose exec backend python manage.py createsuperuser

# Access application
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000/api/
# Admin Panel: http://localhost:8000/admin/
```

### Option 2: Local Development

#### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
nano .env  # Configure with your settings

# Create database
mysql -u root -p << EOF
CREATE DATABASE face_attendance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EOF

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Start development server
python manage.py runserver 0.0.0.0:8000
```

#### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env
nano .env  # Set REACT_APP_API_URL=http://localhost:8000/api/

# Start development server
npm start
```

---

## 📦 Project Structure

```
AI_Face_Attendance_System/
├── backend/                          # Django REST API
│   ├── attendance_system/            # Django project settings
│   │   ├── settings.py              # Production-grade configuration
│   │   ├── urls.py                  # URL routing
│   │   └── exception_handlers.py    # Custom error handling
│   ├── students/                     # Student management app
│   │   ├── models.py                # Enhanced Student model
│   │   ├── serializers.py           # REST serializers
│   │   ├── views.py                 # API endpoints
│   │   └── urls.py                  # Student routes
│   ├── attendance/                   # Attendance tracking app
│   │   ├── models.py                # Attendance model
│   │   ├── serializers.py           # Serializers
│   │   ├── views.py                 # Attendance endpoints
│   │   └── urls.py                  # Routes
│   ├── ai/                           # Face recognition module
│   │   └── face_service.py          # Face recognition logic
│   ├── ai_model/                     # Face encoding utilities
│   │   ├── capture_faces.py
│   │   ├── encode_faces.py
│   │   ├── recognize_faces.py
│   │   └── dataset/                 # Face dataset
│   ├── manage.py                     # Django management
│   ├── requirements.txt              # Python dependencies
│   ├── Dockerfile                    # Container image
│   └── .env.example                  # Environment template
│
├── frontend/                         # React application
│   ├── src/
│   │   ├── components/              # React components
│   │   │   ├── AdminDashboard.js    # Professional admin interface
│   │   │   ├── AdminDashboard.css   # Admin styling
│   │   │   ├── StudentDashboard.js
│   │   │   ├── Login.js
│   │   │   └── [Other components]
│   │   ├── services/
│   │   │   └── api.js               # Professional API client
│   │   ├── App.js                   # Main app component
│   │   └── index.js                 # Entry point
│   ├── package.json                 # Node dependencies
│   ├── Dockerfile                    # Container image
│   └── .env.example                  # Environment template
│
├── PRODUCTION_DEPLOYMENT_GUIDE.md   # Complete deployment guide
├── SETUP_GUIDE.md                   # This file
├── docker-compose.yml               # Multi-container orchestration
├── nginx.conf                        # Web server configuration
├── .env.example                      # Root environment template
└── README.md                         # Project overview
```

---

## 🔧 Configuration

### Backend .env

```ini
# Security
DEBUG=False
SECRET_KEY=your-very-secret-key-generated-via-python
ALLOWED_HOSTS=localhost,127.0.0.1,your-domain.com

# Database
DB_ENGINE=django.db.backends.mysql
DB_NAME=face_attendance_db
DB_USER=root
DB_PASSWORD=your-secure-password
DB_HOST=localhost
DB_PORT=3306

# CORS
CORS_ALLOWED_ORIGINS=http://localhost:3000,https://your-domain.com

# Face Recognition
FACE_ENCODING_MODEL=hog
MIN_CONFIDENCE_THRESHOLD=0.6

# Logging
DJANGO_LOG_LEVEL=INFO
```

### Frontend .env

```ini
REACT_APP_API_URL=http://localhost:8000/api/
REACT_APP_ENVIRONMENT=development
REACT_APP_SESSION_TIMEOUT=3600000
REACT_APP_LOG_LEVEL=debug
```

---

## 🗄️ Database Schema

### Students Table
```sql
CREATE TABLE students (
  id INT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(50) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(254) UNIQUE NOT NULL,
  face_image VARCHAR(100),
  face_encoding LONGTEXT,
  created_at DATETIME AUTO_NOW_ADD,
  updated_at DATETIME AUTO_NOW,
  is_active BOOLEAN DEFAULT TRUE,
  last_login DATETIME NULL,
  KEY idx_username (username),
  KEY idx_email (email),
  KEY idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

### Attendance Table
```sql
CREATE TABLE attendance (
  id INT PRIMARY KEY AUTO_INCREMENT,
  student_id INT NOT NULL,
  attendance_date DATE NOT NULL,
  status VARCHAR(20),
  confidence_score FLOAT,
  created_at DATETIME AUTO_NOW_ADD,
  FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
  KEY idx_student_id (student_id),
  KEY idx_date (attendance_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

---

## 🧪 Testing

### Run Backend Tests

```bash
cd backend
python manage.py test
# or with pytest
pytest
pytest --cov  # With coverage
```

### Run Frontend Tests

```bash
cd frontend
npm test
npm run test:coverage
```

---

## 📝 API Endpoints

### Authentication
- `POST /api/students/login/` - Student login
- `POST /api/users/login/` - Admin login

### Student Management
- `GET /api/students/admin/students/` - List all students
- `POST /api/students/register/` - Register new student
- `DELETE /api/students/admin/delete/<id>/` - Delete student
- `GET /api/students/admin/statistics/` - Get statistics

### Attendance
- `POST /api/attendance/mark/` - Mark attendance
- `GET /api/attendance/report/<student_id>/` - Get attendance report
- `GET /api/attendance/admin/dashboard/` - Admin dashboard data

---

## 🔐 Security Best Practices

### Before Deployment

1. **Generate Secure Secret Key**
   ```python
   from django.core.management.utils import get_random_secret_key
   print(get_random_secret_key())
   ```

2. **Use Environment Variables**
   - Never commit `.env` files
   - Use strong database passwords
   - Use HTTPS in production

3. **Update ALLOWED_HOSTS**
   - Set to your actual domain
   - Restrict CORS origins

4. **Enable Security Middleware**
   ```python
   DEBUG = False
   SECURE_SSL_REDIRECT = True
   SESSION_COOKIE_SECURE = True
   CSRF_COOKIE_SECURE = True
   ```

5. **Database Backups**
   ```bash
   mysqldump -u root -p face_attendance_db > backup.sql
   ```

---

## 🐛 Troubleshooting

### Face Recognition Not Working
```bash
# Install with no cache
pip install --no-cache-dir face-recognition

# On macOS M1/M2
conda install -c conda-forge face-recognition
```

### Database Connection Error
```bash
# Check MySQL is running
sudo service mysql status
sudo service mysql start

# Verify credentials
mysql -u root -p -h localhost
```

### CORS Errors
- Update CORS_ALLOWED_ORIGINS in .env
- Clear browser cache
- Verify API_URL in frontend .env

### Static Files Not Loading
```bash
python manage.py collectstatic --noinput
```

---

## 📊 Monitoring & Logs

### View Django Logs
```bash
tail -f logs/attendance_system.log
tail -f logs/errors.log
```

### View Docker Logs
```bash
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f mysql
```

---

## 🚢 Production Deployment

### Using AWS EC2
```bash
# SSH into instance
ssh -i key.pem ubuntu@your-instance-ip

# Clone and setup
git clone <repo>
cd AI_Face_Attendance_System
docker-compose up -d

# Get SSL certificate
sudo apt install certbot python3-certbot-nginx
sudo certbot certonly --standalone -d your-domain.com
```

### Using Heroku
```bash
# Create Procfile
web: gunicorn attendance_system.wsgi

# Deploy
git push heroku main
heroku run python manage.py migrate
```

---

## 📱 Desktop & Mobile Access

### Access from Mobile Device on Local Network
```bash
# Find your machine's IP
ipconfig getifaddr en0  # macOS
ip addr show            # Linux
ipconfig                # Windows

# Update frontend .env
REACT_APP_API_URL=http://your-ip:8000/api/

# Update Nginx/Django ALLOWED_HOSTS
ALLOWED_HOSTS=your-ip,localhost
```

---

## 💡 Tips & Best Practices

1. **Development**
   - Use debug mode with `DEBUG=True`
   - Use detailed logging
   - Keep `.env` secure

2. **Staging**
   - Mirror production setup
   - Test all features
   - Load testing

3. **Production**
   - `DEBUG=False`
   - Use strong passwords
   - Regular backups
   - Monitor logs
   - Use HTTPS
   - Rate limiting enabled

---

## 📞 Support

For issues and questions:
1. Check logs: `logs/` directory
2. Review error messages in browser console
3. Check API responses in Network tab
4. Verify environment variables

---

**Last Updated**: January 30, 2025
**Version**: 1.0.0
