# 🚀 Deployment Guide

This guide covers deploying the AI Face Recognition Attendance System to production.

## 📋 Pre-Deployment Checklist

- [ ] All features tested locally
- [ ] Database migrations created and tested
- [ ] Environment variables configured
- [ ] Static files collected
- [ ] Security settings reviewed
- [ ] Backup strategy in place

---

## 🔒 Security Checklist

### Django Settings

1. **Change SECRET_KEY**

```python
# Generate new secret key
from django.core.management.utils import get_random_secret_key
print(get_random_secret_key())
```

2. **Set DEBUG = False**

```python
DEBUG = False
```

3. **Configure ALLOWED_HOSTS**

```python
ALLOWED_HOSTS = ['yourdomain.com', 'www.yourdomain.com']
```

4. **Use Environment Variables**

```python
import os
from pathlib import Path

SECRET_KEY = os.environ.get('SECRET_KEY')
DEBUG = os.environ.get('DEBUG', 'False') == 'True'
```

5. **Database Password**

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST', 'localhost'),
        'PORT': os.environ.get('DB_PORT', '3306'),
    }
}
```

6. **CORS Settings**

```python
CORS_ALLOWED_ORIGINS = [
    "https://yourdomain.com",
    "https://www.yourdomain.com",
]
```

---

## 🖥️ Deployment Options

### Option 1: Traditional Server (Ubuntu/Linux)

#### 1. Install System Dependencies

```bash
sudo apt update
sudo apt install python3-pip python3-venv nginx mysql-server
sudo apt install build-essential cmake
sudo apt install libopenblas-dev liblapack-dev
sudo apt install libx11-dev libgtk-3-dev
```

#### 2. Clone Repository

```bash
cd /var/www
sudo git clone https://github.com/YOUR_USERNAME/AI_Face_Attendance_System.git
cd AI_Face_Attendance_System
```

#### 3. Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install gunicorn
```

#### 4. Configure Environment

```bash
sudo nano /etc/environment
# Add:
SECRET_KEY="your-generated-secret-key"
DEBUG="False"
DB_PASSWORD="your-database-password"
```

#### 5. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

#### 6. Database Migration

```bash
python manage.py migrate
python manage.py createsuperuser
```

#### 7. Gunicorn Configuration

Create `/etc/systemd/system/attendance.service`:

```ini
[Unit]
Description=AI Attendance System
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/AI_Face_Attendance_System/backend
Environment="PATH=/var/www/AI_Face_Attendance_System/backend/venv/bin"
ExecStart=/var/www/AI_Face_Attendance_System/backend/venv/bin/gunicorn \
          --workers 3 \
          --bind 127.0.0.1:8000 \
          attendance_system.wsgi:application

[Install]
WantedBy=multi-user.target
```

Start service:

```bash
sudo systemctl start attendance
sudo systemctl enable attendance
```

#### 8. Nginx Configuration

Create `/etc/nginx/sites-available/attendance`:

```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    client_max_body_size 10M;

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /media/ {
        alias /var/www/AI_Face_Attendance_System/backend/media/;
    }

    location /static/ {
        alias /var/www/AI_Face_Attendance_System/backend/staticfiles/;
    }

    location / {
        root /var/www/AI_Face_Attendance_System/frontend/build;
        try_files $uri /index.html;
    }
}
```

Enable site:

```bash
sudo ln -s /etc/nginx/sites-available/attendance /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### 9. Frontend Build

```bash
cd /var/www/AI_Face_Attendance_System/frontend
npm install
npm run build
```

#### 10. SSL Certificate (Let's Encrypt)

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

### Option 2: Docker Deployment

#### 1. Create Dockerfile (Backend)

`backend/Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "attendance_system.wsgi:application"]
```

#### 2. Create Dockerfile (Frontend)

`frontend/Dockerfile`:

```dockerfile
FROM node:16-alpine as build

WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

#### 3. Docker Compose

`docker-compose.yml`:

```yaml
version: "3.8"

services:
  db:
    image: mysql:8.0
    environment:
      MYSQL_DATABASE: face_attendance_db
      MYSQL_ROOT_PASSWORD: ${DB_PASSWORD}
    volumes:
      - mysql_data:/var/lib/mysql
    ports:
      - "3306:3306"

  backend:
    build: ./backend
    environment:
      SECRET_KEY: ${SECRET_KEY}
      DEBUG: "False"
      DB_HOST: db
      DB_PASSWORD: ${DB_PASSWORD}
    volumes:
      - ./backend/media:/app/media
    ports:
      - "8000:8000"
    depends_on:
      - db

  frontend:
    build: ./frontend
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  mysql_data:
```

#### 4. Deploy with Docker

```bash
docker-compose up -d
docker-compose exec backend python manage.py migrate
docker-compose exec backend python manage.py createsuperuser
```

---

### Option 3: Cloud Platform (Heroku)

#### 1. Install Heroku CLI

```bash
curl https://cli-assets.heroku.com/install.sh | sh
heroku login
```

#### 2. Create Heroku App

```bash
heroku create your-app-name
```

#### 3. Add MySQL Addon

```bash
heroku addons:create cleardb:ignite
```

#### 4. Configure Environment

```bash
heroku config:set SECRET_KEY="your-secret-key"
heroku config:set DEBUG="False"
```

#### 5. Deploy

```bash
git push heroku main
heroku run python backend/manage.py migrate
heroku run python backend/manage.py createsuperuser
```

---

### Option 4: AWS EC2

#### 1. Launch EC2 Instance

- Ubuntu Server 20.04 LTS
- t2.medium or higher
- Configure security groups (ports 80, 443, 22)

#### 2. Connect and Setup

Follow "Option 1: Traditional Server" steps

#### 3. RDS for MySQL (Optional)

- Create RDS MySQL instance
- Update Django settings with RDS endpoint

#### 4. S3 for Media Files (Optional)

Install boto3:

```bash
pip install boto3 django-storages
```

Update settings:

```python
AWS_ACCESS_KEY_ID = os.environ.get('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = os.environ.get('AWS_SECRET_ACCESS_KEY')
AWS_STORAGE_BUCKET_NAME = os.environ.get('AWS_STORAGE_BUCKET_NAME')
AWS_S3_REGION_NAME = 'us-east-1'

DEFAULT_FILE_STORAGE = 'storages.backends.s3boto3.S3Boto3Storage'
```

---

## 🧪 Testing Deployment

### Health Check Endpoints

Add to Django urls:

```python
from django.http import JsonResponse

def health_check(request):
    return JsonResponse({
        "status": "healthy",
        "database": "connected"
    })

urlpatterns = [
    path('health/', health_check),
    # ... other paths
]
```

Test:

```bash
curl https://yourdomain.com/api/health/
```

---

## 📊 Monitoring

### 1. Application Monitoring

Install Sentry:

```bash
pip install sentry-sdk
```

Configure in settings.py:

```python
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration

sentry_sdk.init(
    dsn="your-sentry-dsn",
    integrations=[DjangoIntegration()],
    traces_sample_rate=1.0,
)
```

### 2. Server Monitoring

Install monitoring tools:

```bash
sudo apt install htop iotop nethogs
```

### 3. Log Management

Configure logging in settings.py:

```python
LOGGING = {
    'version': 1,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': '/var/log/attendance/app.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'INFO',
        },
    },
}
```

---

## 🔄 Backup Strategy

### Database Backup

Create backup script `/usr/local/bin/backup-db.sh`:

```bash
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
mysqldump -u root -p$DB_PASSWORD face_attendance_db > /backups/db_$DATE.sql
find /backups -name "db_*.sql" -mtime +7 -delete
```

Add to crontab:

```bash
0 2 * * * /usr/local/bin/backup-db.sh
```

### Media Files Backup

```bash
rsync -avz /var/www/AI_Face_Attendance_System/backend/media/ /backups/media/
```

---

## 🚨 Troubleshooting

### Issue: Face recognition not working

- Install system dependencies
- Check cv2 import
- Verify dlib installation

### Issue: Database connection failed

- Check MySQL service status
- Verify credentials
- Check firewall rules

### Issue: Static files not loading

- Run `collectstatic`
- Check Nginx configuration
- Verify file permissions

---

## 📞 Support

For deployment issues, create an issue on GitHub or contact support.

---

**Good luck with your deployment! 🚀**
