# 🎓 AI Face Recognition Attendance System

**Industry-Grade Full-Stack Web Application**  
_Final Year Major Project - BCA_

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.0+-green.svg)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/React-18.0+-61DAFB.svg)](https://reactjs.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0+-orange.svg)](https://www.mysql.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [System Architecture](#system-architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)
- [Security Features](#security-features)
- [Demo Credentials](#demo-credentials)
- [Screenshots](#screenshots)
- [Future Enhancements](#future-enhancements)
- [Contributing](#contributing)
- [License](#license)

---

## 🎯 Overview

A **production-grade** facial recognition-based attendance system built with modern web technologies. This system enables automated attendance marking using AI-powered face recognition, eliminating manual attendance processes and ensuring accuracy.

### Key Highlights

✅ **Role-Based Authentication** - Separate login for Admin and Students  
✅ **Real-time Face Recognition** - Browser-based webcam capture (no manual backend scripts)  
✅ **One-to-One Verification** - Attendance linked ONLY to logged-in student  
✅ **Duplicate Prevention** - One attendance per student per day  
✅ **Secure Password Hashing** - Django's industry-standard password encryption  
✅ **Clean REST API** - Django REST Framework with proper serializers  
✅ **Responsive UI** - Modern React frontend with professional styling  
✅ **MySQL Database** - Production-ready relational database

---

## ✨ Features

### Admin Features

- ✅ Secure admin authentication (Django superuser)
- ✅ Add students with face image upload
- ✅ Automatic face encoding generation
- ✅ Face validation (rejects no face / multiple faces)
- ✅ View all attendance records
- ✅ Export attendance reports

### Student Features

- ✅ Secure student login (custom Student model)
- ✅ Browser-based webcam attendance marking
- ✅ Real-time face matching feedback
- ✅ View personal attendance history
- ✅ Attendance statistics (Present/Absent/Percentage)

### AI/ML Features

- ✅ Face detection using dlib's HOG algorithm
- ✅ 128-dimensional face encoding (face_recognition library)
- ✅ Face distance calculation for matching
- ✅ Confidence score for each attendance record
- ✅ Automatic rejection of invalid images

---

## 🛠️ Tech Stack

### Frontend

- **React.js** - Modern UI framework
- **Axios** - HTTP client for API calls
- **CSS3** - Custom styling with gradients and animations

### Backend

- **Django 5.0+** - Python web framework
- **Django REST Framework** - RESTful API development
- **MySQL** - Relational database
- **django-cors-headers** - CORS handling

### AI/ML

- **OpenCV (cv2)** - Image processing
- **face_recognition** - Face detection and encoding (dlib-based)
- **NumPy** - Numerical operations
- **dlib** - Machine learning algorithms

### Tools & Deployment

- **Git** - Version control
- **npm** - Node package manager
- **pip** - Python package manager
- **MySQL Workbench** - Database management

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT (Browser)                         │
│                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐ │
│  │ Admin Login  │    │Student Login │    │   Webcam     │ │
│  │   Portal     │    │   Portal     │    │   Capture    │ │
│  └──────────────┘    └──────────────┘    └──────────────┘ │
│           │                  │                    │         │
│           └──────────────────┼────────────────────┘         │
│                              │                              │
└──────────────────────────────┼──────────────────────────────┘
                               │ HTTP/REST API
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                     DJANGO BACKEND                           │
│                                                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │              REST API Layer (DRF)                      │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐  │ │
│  │  │  Students   │  │ Attendance  │  │    Admin     │  │ │
│  │  │   Routes    │  │   Routes    │  │   Routes     │  │ │
│  │  └─────────────┘  └─────────────┘  └──────────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
│                              │                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │         Business Logic & Services                      │ │
│  │  ┌──────────────────┐    ┌─────────────────────────┐  │ │
│  │  │  Face Service    │    │   Authentication        │  │ │
│  │  │  - Encoding      │    │   - Password Hashing    │  │ │
│  │  │  - Matching      │    │   - Role Verification   │  │ │
│  │  └──────────────────┘    └─────────────────────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
│                              │                              │
│  ┌────────────────────────────────────────────────────────┐ │
│  │                   ORM Layer                            │ │
│  │  ┌──────────┐  ┌──────────┐  ┌────────────────────┐  │ │
│  │  │ Student  │  │ Encoding │  │    Attendance      │  │ │
│  │  │  Model   │  │  Model   │  │      Model         │  │ │
│  │  └──────────┘  └──────────┘  └────────────────────┘  │ │
│  └────────────────────────────────────────────────────────┘ │
│                              │                              │
└──────────────────────────────┼──────────────────────────────┘
                               │
┌──────────────────────────────▼──────────────────────────────┐
│                      MySQL DATABASE                          │
│                                                              │
│  Tables: students, face_encodings, attendance, auth_user    │
└──────────────────────────────────────────────────────────────┘
```

---

## 📦 Prerequisites

Before you begin, ensure you have the following installed:

### Required Software

| Software | Version | Download Link                                   |
| -------- | ------- | ----------------------------------------------- |
| Python   | 3.8+    | [python.org](https://www.python.org/downloads/) |
| Node.js  | 16+     | [nodejs.org](https://nodejs.org/)               |
| MySQL    | 8.0+    | [mysql.com](https://dev.mysql.com/downloads/)   |
| Git      | Latest  | [git-scm.com](https://git-scm.com/downloads)    |

### System Requirements

- **OS**: Windows 10/11, macOS, or Linux
- **RAM**: 4GB minimum (8GB recommended)
- **Disk Space**: 2GB free space
- **Webcam**: Required for attendance marking
- **Internet**: Required for initial package installation

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/AI_Face_Attendance_System.git
cd AI_Face_Attendance_System
```

### 2. Database Setup

Open MySQL Command Line or MySQL Workbench:

```sql
CREATE DATABASE face_attendance_db;
USE face_attendance_db;
```

### 3. Backend Setup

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
```

**⚙️ Configure Database Settings**

Edit `backend/attendance_system/settings.py`:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'face_attendance_db',
        'USER': 'root',
        'PASSWORD': 'your-secure-password',
        'HOST': '127.0.0.1',
        'PORT': '3306',
    }
}
```

**📊 Run Migrations**

```bash
python manage.py makemigrations
python manage.py migrate
```

**👤 Create Admin Superuser**

```bash
python manage.py createsuperuser
# Enter username, email, and password
```

**🧪 Create Test Students (Optional)**

```bash
python manage.py create_test_students
```

This creates test students with credentials:

- `harsh` / `harsh123`
- `student1` / `pass123`
- `student2` / `pass123`

**▶️ Run Backend Server**

```bash
python manage.py runserver 8000
```

Backend will be available at: `http://127.0.0.1:8000`

### 4. Frontend Setup

Open a **new terminal**:

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

Frontend will open at: `http://localhost:3000`

---

## 💻 Usage

### Admin Workflow

1. Visit `http://localhost:3000`
2. Click **"👨‍💼 Admin Login"**
3. Enter superuser credentials
4. Click **"Add Student"**
5. Fill student details:
   - Username (unique)
   - Password
   - Name
   - Email
   - Upload clear face image (one face only)
6. System validates image and creates student
7. View attendance reports

### Student Workflow

1. Visit `http://localhost:3000`
2. Click **"👤 Student Login"**
3. Enter student credentials
4. Click **"Mark Attendance"**
5. Allow browser webcam access
6. Position face in camera view
7. Click **"Capture & Submit"**
8. System matches face and marks attendance
9. View attendance history

---

## 📡 API Documentation

### Authentication Endpoints

#### Student Login

```http
POST /api/students/login/
Content-Type: application/json

{
  "username": "harsh",
  "password": "harsh123"
}

Response:
{
  "message": "Login successful",
  "student_id": 1,
  "username": "harsh",
  "name": "Harsh Shakya",
  "email": "harshshakya@gmail.com"
}
```

#### Student Sign Up

```http
POST /api/students/register/
Content-Type: multipart/form-data

name: Student's full name
username: unique username
email: student@example.com
password: at least 6 characters
face_image: clear image containing exactly one face
```

Successful registration creates an active account; the student can then log in.

#### Admin Login

```http
POST /api/students/admin/login/
Content-Type: application/json

{
  "username": "admin",
  "password": "admin123"
}

Response:
{
  "message": "Admin login successful",
  "admin_id": 1,
  "username": "admin",
  "email": "admin@example.com"
}
```

#### Admin Sign Up

Both admin and student registration require an emailed six-digit verification
code. Configure SMTP settings in `backend/.env` for direct backend runs, or in
the repository-root `.env` when using Docker Compose.
Codes expire after 10 minutes and can be requested once per minute per email.
Anyone who verifies an email can create an admin staff account; these accounts
are not superusers.

```http
POST /api/students/admin/register/send-verification-code/
Content-Type: application/json

{
  "email": "admin@example.com"
}
```

Then submit the emailed code with the registration:

```http
POST /api/students/admin/register/
Content-Type: application/json

{
  "name": "Admin name",
  "username": "admin_username",
  "email": "admin@example.com",
  "password": "a-strong-password",
  "verification_code": "123456"
}
```

Student registration follows the same verification process via
`POST /api/students/register/send-verification-code/`; include
`verification_code` in the multipart registration request.

### Student Management

#### Create Student (Admin Only)

```http
POST /api/students/admin/create-student/
Content-Type: multipart/form-data

{
  "username": "newstudent",
  "password": "pass123",
  "name": "John Doe",
  "email": "john@example.com",
  "face_image": <file>
}

Response:
{
  "message": "Student created successfully",
  "student_id": 3,
  "username": "newstudent",
  "name": "John Doe"
}
```

### Attendance Endpoints

#### Mark Attendance

```http
POST /api/attendance/mark/
Content-Type: application/json

{
  "student_id": 1,
  "image": "data:image/jpeg;base64,/9j/4AAQ..."
}

Response:
{
  "status": "Present",
  "confidence": 87.45,
  "message": "Face matched successfully"
}
```

#### Get Attendance Report

```http
GET /api/attendance/report/
Optional Query Params:
  - student_id: Filter by student
  - date: Filter by date (YYYY-MM-DD)
  - status: Filter by status (Present/Absent)

Response:
{
  "count": 10,
  "data": [
    {
      "id": 1,
      "student": {
        "id": 1,
        "username": "harsh",
        "name": "Harsh Shakya",
        "email": "harshshakya@gmail.com"
      },
      "date": "2026-01-29",
      "time": "10:30:45",
      "status": "Present",
      "confidence": 87.45
    }
  ]
}
```

#### Student Attendance History

```http
GET /api/attendance/student/{student_id}/history/

Response:
{
  "student": {
    "id": 1,
    "name": "Harsh Shakya",
    "username": "harsh"
  },
  "summary": {
    "total_records": 20,
    "present": 18,
    "absent": 2,
    "attendance_percentage": 90.0
  },
  "records": [...]
}
```

---

## 📁 Project Structure

```
AI_Face_Attendance_System/
│
├── backend/                      # Django Backend
│   ├── manage.py                 # Django management script
│   ├── requirements.txt          # Python dependencies
│   │
│   ├── attendance_system/        # Project settings
│   │   ├── settings.py           # Main configuration
│   │   ├── urls.py               # Root URL routing
│   │   └── wsgi.py               # WSGI config
│   │
│   ├── students/                 # Student app
│   │   ├── models.py             # Student model
│   │   ├── views.py              # Authentication views
│   │   ├── serializers.py        # DRF serializers
│   │   ├── urls.py               # Student routes
│   │   └── management/
│   │       └── commands/
│   │           └── create_test_students.py
│   │
│   ├── attendance/               # Attendance app
│   │   ├── models.py             # Attendance & Encoding models
│   │   ├── views.py              # Attendance marking logic
│   │   ├── serializers.py        # Attendance serializers
│   │   └── urls.py               # Attendance routes
│   │
│   ├── ai/                       # AI services
│   │   └── face_service.py       # Face encoding logic
│   │
│   ├── ai_model/                 # AI utilities
│   │   ├── face_recognition_utils.py
│   │   └── dataset/              # Face images storage
│   │
│   └── media/                    # Uploaded files
│       └── faces/                # Student face images
│
├── frontend/                     # React Frontend
│   ├── package.json              # Node dependencies
│   ├── public/
│   │   └── index.html
│   │
│   └── src/
│       ├── App.js                # Main app component
│       ├── App.css               # Global styles
│       │
│       ├── components/           # React components
│       │   ├── StudentLogin.js
│       │   ├── AdminLogin.js
│       │   ├── StudentDashboard.js
│       │   ├── AdminDashboard.js
│       │   ├── FaceAttendance.js
│       │   ├── AdminAddStudent.js
│       │   ├── AttendanceReport.js
│       │   └── Auth.css
│       │
│       └── services/
│           └── api.js            # Axios API configuration
│
├── .gitignore                    # Git ignore file
├── README.md                     # Project documentation
└── LICENSE                       # License file
```

---

## 🔒 Security Features

1. **Password Hashing**
   - Django's `make_password()` and `check_password()`
   - PBKDF2 algorithm with SHA256

2. **Role Separation**
   - Admin: Django's `auth_user` table (superuser only)
   - Students: Custom `students` table (no admin access)

3. **Input Validation**
   - Server-side validation for all inputs
   - Duplicate prevention (unique usernames)
   - Face image validation (exactly one face)

4. **CORS Protection**
   - Configured for specific origins
   - Prevents unauthorized cross-origin requests

5. **One-to-One Verification**
   - Attendance linked ONLY to logged-in student
   - No student can mark for another

6. **Duplicate Prevention**
   - Database constraint: unique (student, date)
   - One attendance per student per day

7. **Secure Image Handling**
   - Images stored in `media/` directory
   - Face encodings stored as binary data
   - Prevents unauthorized access

---

## 🔑 Demo Credentials

### Admin Access

```
Username: admin
Password: [Set during createsuperuser]
```

### Test Students

```
Username: harsh
Password: harsh123

Username: student1
Password: pass123

Username: student2
Password: pass123
```

---

## 📸 Screenshots

### Role Selection Screen

Beautiful landing page with role-based navigation

### Student Login

Clean authentication interface with validation

### Face Attendance

Real-time webcam capture with instant feedback

### Admin Dashboard

Student management and attendance reporting

### Attendance Report

Comprehensive attendance history with statistics

---

## 🚀 Future Enhancements

- [ ] Multi-factor authentication (MFA)
- [ ] Email notifications for attendance
- [ ] Export reports to PDF/Excel
- [ ] Real-time dashboard with charts
- [ ] Batch face enrollment
- [ ] Geolocation-based attendance
- [ ] Mobile app (React Native)
- [ ] Docker containerization
- [ ] Cloud deployment (AWS/Azure)
- [ ] Attendance analytics with ML predictions

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Harsh Kumar**  
BCA Final Year Student  
[GitHub](https://github.com/haxzh) | [LinkedIn](https://linkedin.com/in/haxzh) | [Email](mailto:harshshakya908431@gmail.com)

---

## 🙏 Acknowledgments

- [Django Documentation](https://docs.djangoproject.com/)
- [React Documentation](https://reactjs.org/)
- [face_recognition Library](https://github.com/ageitgey/face_recognition)
- [OpenCV](https://opencv.org/)
- [dlib](http://dlib.net/)

---

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Issues](https://github.com/haxzh/AI_Face_Attendance_System/issues) page
2. Create a new issue with detailed description
3. Contact via email: harshshakya908431@gmail.com

---

## ⭐ Show Your Support

If this project helped you, please give it a ⭐ on GitHub!

---

**Made with ❤️ for Final Year Project**
