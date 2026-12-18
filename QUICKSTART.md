# ⚡ Quick Start Guide

Get the AI Face Recognition Attendance System running in 10 minutes!

---

## 🎯 Prerequisites Check

Before starting, ensure you have:
- ✅ Python 3.8+ installed (`python --version`)
- ✅ Node.js 16+ installed (`node --version`)
- ✅ MySQL 8.0+ installed and running
- ✅ Git installed (`git --version`)
- ✅ Webcam connected

---

## 🚀 Quick Setup (Windows)

### 1️⃣ Database Setup (2 minutes)

Open **MySQL Command Line** or **MySQL Workbench**:

```sql
CREATE DATABASE face_attendance_db;
SHOW DATABASES;
```

### 2️⃣ Backend Setup (3 minutes)

Open **PowerShell** or **Command Prompt**:

```powershell
# Navigate to project
cd d:\Project\React\AI_Face_Attendance_System\backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies (this may take 2-3 minutes)
pip install -r requirements.txt

# Configure database password
# Edit backend/attendance_system/settings.py
# Change: 'PASSWORD': 'YOUR_MYSQL_PASSWORD'

# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser
# Enter: username, email, password

# Create test students (optional)
python manage.py create_test_students

# Start backend server
python manage.py runserver 8000
```

✅ Backend should now be running at: **http://127.0.0.1:8000**

### 3️⃣ Frontend Setup (2 minutes)

Open **NEW PowerShell/Command Prompt** window:

```powershell
# Navigate to frontend
cd d:\Project\React\AI_Face_Attendance_System\frontend

# Install dependencies (this may take 1-2 minutes)
npm install

# Start frontend server
npm start
```

✅ Frontend should open automatically at: **http://localhost:3000**

### 4️⃣ Test the System (3 minutes)

#### Test Student Login:
1. Go to http://localhost:3000
2. Click **"👤 Student Login"**
3. Enter credentials:
   - Username: `harsh`
   - Password: `harsh123`
4. Click **"Mark Attendance"**
5. Allow webcam access
6. Position your face and capture
7. See attendance result

#### Test Admin Login:
1. Go to http://localhost:3000
2. Click **"👨‍💼 Admin Login"**
3. Enter superuser credentials (created in step 2)
4. Click **"Add Student"**
5. Upload a clear face image
6. Submit and verify

---

## 🎓 Demo Credentials

### Admin
```
Username: [Your superuser username]
Password: [Your superuser password]
```

### Students (Test Data)
```
Username: harsh
Password: harsh123

Username: student1
Password: pass123

Username: student2
Password: pass123
```

---

## 🐛 Quick Troubleshooting

### Backend won't start?
```powershell
# Check if port 8000 is available
netstat -ano | findstr :8000

# If occupied, use different port
python manage.py runserver 8001
```

### Frontend won't start?
```powershell
# Check if port 3000 is available
netstat -ano | findstr :3000

# If occupied, it will prompt for different port
```

### Database connection error?
- Check MySQL is running: `services.msc` → MySQL80
- Verify password in `settings.py`
- Ensure database `face_attendance_db` exists

### Module not found error?
```powershell
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Webcam not working?
- Check browser permissions (Chrome: Settings → Privacy → Camera)
- Try different browser (Chrome/Edge recommended)
- Ensure no other app is using webcam

---

## 📂 Project URLs

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend | http://localhost:3000 | Main application |
| Backend API | http://127.0.0.1:8000 | REST API |
| Django Admin | http://127.0.0.1:8000/admin | Admin panel |
| API Docs | http://127.0.0.1:8000/api/ | API endpoints |

---

## 🔄 Daily Workflow

### Start Development:
```powershell
# Terminal 1: Backend
cd backend
venv\Scripts\activate
python manage.py runserver 8000

# Terminal 2: Frontend
cd frontend
npm start
```

### Stop Development:
- Press `Ctrl + C` in both terminals
- Type `deactivate` to exit virtual environment

---

## 📱 Next Steps

After successful setup:

1. ✅ **Customize**: Change branding, colors in frontend
2. ✅ **Add Students**: Use admin panel to add real students
3. ✅ **Test Thoroughly**: Try all features (login, attendance, reports)
4. ✅ **Deploy**: Follow DEPLOYMENT.md for production setup
5. ✅ **Upload to GitHub**: Follow GITHUB_UPLOAD_GUIDE.md

---

## 💡 Pro Tips

1. **Use two terminals**: One for backend, one for frontend
2. **Keep virtual environment activated**: While working on backend
3. **Clear browser cache**: If frontend doesn't update
4. **Check console**: Browser DevTools (F12) for frontend errors
5. **Check terminal**: Backend terminal for API errors

---

## 📞 Still Stuck?

1. Read detailed README.md
2. Check DEPLOYMENT.md for advanced setup
3. Review error messages carefully
4. Search error on Google/Stack Overflow
5. Create GitHub issue with error details

---

## ✅ Success Checklist

After setup, you should see:

- [ ] Backend server running without errors
- [ ] Frontend opens in browser
- [ ] Student login works
- [ ] Webcam captures image
- [ ] Attendance marks successfully
- [ ] Admin can add students
- [ ] Database has records

---

**You're all set! Happy coding! 🎉**
