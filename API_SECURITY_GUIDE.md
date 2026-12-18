# AI Face Recognition Attendance System - API Security Guide

## 🔐 Security Overview

This guide covers security best practices for the AI Face Recognition Attendance System API.

---

## 1. Authentication & Authorization

### JWT Token Management

```python
# Backend - Token creation on login
from rest_framework_jwt.views import obtain_jwt_token

POST /api/token/
Content-Type: application/json

{
  "username": "admin_user",
  "password": "password123"
}

Response:
{
  "token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Using Tokens in Requests

```javascript
// Frontend - Add token to all requests
API.interceptors.request.use(config => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers['Authorization'] = `Bearer ${token}`;
  }
  return config;
});
```

### Role-Based Access Control (RBAC)

```python
# Backend - Permission classes
from rest_framework.permissions import IsAuthenticated, IsAdminUser

class StudentListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Only authenticated users can access
        if not request.user.is_staff:
            return Response(status=403)  # Forbidden
```

---

## 2. Input Validation & Sanitization

### Serializer Validation

```python
# Backend - Validate student registration
from rest_framework import serializers

class StudentRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        min_length=8,
        max_length=50,
        write_only=True,
        style={'input_type': 'password'}
    )
    
    class Meta:
        model = Student
        fields = ['username', 'email', 'password', 'name']
    
    def validate_username(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("Username must be at least 3 characters")
        if Student.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists")
        return value
    
    def validate_email(self, value):
        if not '@' in value:
            raise serializers.ValidationError("Enter a valid email address")
        if Student.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already in use")
        return value
    
    def validate_password(self, value):
        if not any(c.isupper() for c in value):
            raise serializers.ValidationError("Password must contain uppercase letter")
        if not any(c.isdigit() for c in value):
            raise serializers.ValidationError("Password must contain digit")
        return value
```

### Frontend Validation

```javascript
// Frontend - Validate before sending
const validateEmail = (email) => {
  const regex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  return regex.test(email);
};

const validatePassword = (password) => {
  return (
    password.length >= 8 &&
    /[A-Z]/.test(password) &&
    /[0-9]/.test(password)
  );
};

const handleSubmit = async (e) => {
  e.preventDefault();
  
  if (!validateEmail(email)) {
    setError('Invalid email format');
    return;
  }
  
  if (!validatePassword(password)) {
    setError('Password must be 8+ chars with uppercase and digit');
    return;
  }
  
  // Proceed with API call
};
```

---

## 3. Password Security

### Hashing Configuration

```python
# backend/attendance_system/settings.py
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 10}
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]
```

### Password Reset (Recommended Implementation)

```python
# backend/students/views.py
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail

class PasswordResetView(APIView):
    def post(self, request):
        email = request.data.get('email')
        
        try:
            student = Student.objects.get(email=email)
            token = default_token_generator.make_token(student)
            
            # Send reset email
            send_mail(
                'Password Reset',
                f'Reset link: http://yourapp.com/reset/{token}',
                'noreply@yourapp.com',
                [email]
            )
            
            return Response({'message': 'Reset link sent'})
        except Student.DoesNotExist:
            # Don't reveal if email exists
            return Response({'message': 'Check your email'})
```

---

## 4. File Upload Security

### Image Validation

```python
# backend/students/serializers.py
from django.core.validators import FileExtensionValidator
from PIL import Image
import io

class StudentSerializer(serializers.ModelSerializer):
    face_image = serializers.ImageField(
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'gif'])
        ],
        required=False
    )
    
    class Meta:
        model = Student
        fields = ['id', 'username', 'name', 'email', 'face_image']
    
    def validate_face_image(self, value):
        # Check file size (max 10MB)
        if value.size > 10 * 1024 * 1024:
            raise serializers.ValidationError("Image must be smaller than 10MB")
        
        # Validate image dimensions
        try:
            img = Image.open(value)
            width, height = img.size
            
            if width < 100 or height < 100:
                raise serializers.ValidationError("Image too small (min 100x100)")
            if width > 4000 or height > 4000:
                raise serializers.ValidationError("Image too large (max 4000x4000)")
            
            # Verify it's a real image
            img.verify()
        except Exception as e:
            raise serializers.ValidationError(f"Invalid image: {str(e)}")
        
        return value
```

### Frontend File Handling

```javascript
// frontend/src/components/AdminAddStudent.js
const handleImageChange = (e) => {
  const file = e.target.files[0];
  
  if (!file) return;
  
  // Validate file type
  const validTypes = ['image/jpeg', 'image/png', 'image/gif'];
  if (!validTypes.includes(file.type)) {
    setError('Only JPEG, PNG, and GIF images allowed');
    return;
  }
  
  // Validate file size (10MB)
  if (file.size > 10 * 1024 * 1024) {
    setError('Image must be smaller than 10MB');
    return;
  }
  
  // Validate image dimensions
  const reader = new FileReader();
  reader.onload = (event) => {
    const img = new Image();
    img.onload = () => {
      if (img.width < 100 || img.height < 100) {
        setError('Image too small (min 100x100)');
        return;
      }
      setImagePreview(event.target.result);
      setFormData({...formData, face_image: file});
    };
    img.onerror = () => setError('Invalid image file');
    img.src = event.target.result;
  };
  reader.readAsDataURL(file);
};
```

---

## 5. Rate Limiting

### Backend Configuration

```python
# backend/attendance_system/settings.py
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle'
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/hour',      # Unauthenticated users
        'user': '1000/hour',     # Authenticated users
        'login': '5/minute',     # Login attempts
    }
}

# Per-endpoint rate limiting
class LoginThrottle(UserRateThrottle):
    scope = 'login'

class StudentLoginView(APIView):
    throttle_classes = [LoginThrottle]
    
    def post(self, request):
        # Login logic
        pass
```

### Custom Rate Limiting

```python
# backend/students/throttles.py
from rest_framework.throttling import BaseThrottle
from django.core.cache import cache
import time

class IPBasedThrottle(BaseThrottle):
    def throttle_success(self):
        return True
    
    def get_throttle_duration(self):
        return 3600  # 1 hour
    
    def throttle_request(self, request):
        ident = self.get_ident(request)
        self.history = cache.get(ident, [])
        now = time.time()
        
        # Drop requests older than throttle duration
        while self.history and self.history[-1] <= now - self.get_throttle_duration():
            self.history.pop()
        
        # If more than 100 requests per hour, throttle
        if len(self.history) >= 100:
            return False
        
        self.history.insert(0, now)
        cache.set(ident, self.history, self.get_throttle_duration())
        return True
```

---

## 6. SQL Injection Prevention

### Safe Database Queries

```python
# ❌ UNSAFE - Never do this
student = Student.objects.raw(f"SELECT * FROM students WHERE username = '{username}'")

# ✅ SAFE - Use ORM
student = Student.objects.get(username=username)

# ✅ SAFE - Use parameterized queries
from django.db import connection
cursor = connection.cursor()
cursor.execute("SELECT * FROM students WHERE username = %s", [username])
student = cursor.fetchone()
```

---

## 7. CORS Configuration

### Secure CORS Setup

```python
# backend/attendance_system/settings.py
CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",         # Development
    "https://yourdomain.com",        # Production
    "https://www.yourdomain.com",    # Production www
]

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]

CORS_ALLOWED_METHODS = ['GET', 'POST', 'PUT', 'DELETE']
```

---

## 8. CSRF Protection

### Token Management

```javascript
// frontend/src/services/api.js
const API = axios.create({
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
});

// Or manually add token
API.interceptors.request.use(config => {
  const token = document.querySelector('[name=csrfmiddlewaretoken]');
  if (token) {
    config.headers['X-CSRFToken'] = token.value;
  }
  return config;
});
```

---

## 9. HTTPS & SSL

### Production Configuration

```python
# backend/attendance_system/settings.py
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
```

### Nginx SSL Configuration

```nginx
server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/ssl/certs/yourdomain.crt;
    ssl_certificate_key /etc/ssl/private/yourdomain.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
}
```

---

## 10. Security Checklist

**Before Production Deployment:**

- [ ] Set `DEBUG = False`
- [ ] Generate strong `SECRET_KEY`
- [ ] Use environment variables for sensitive data
- [ ] Enable HTTPS/SSL
- [ ] Configure CORS restrictions
- [ ] Implement rate limiting
- [ ] Enable HSTS headers
- [ ] Configure secure database password
- [ ] Use parameterized queries
- [ ] Validate all input
- [ ] Sanitize file uploads
- [ ] Regular security updates
- [ ] Implement logging & monitoring
- [ ] Regular backups
- [ ] Use strong session timeouts
- [ ] Implement audit logging
- [ ] Use Web Application Firewall (WAF)
- [ ] Regular security audits

---

## 11. Common Vulnerabilities (OWASP Top 10)

### 1. A01: Broken Authentication
```python
# ❌ Weak
password = request.data.get('password')
if password == user.password:  # Plaintext comparison
    login_user(user)

# ✅ Secure
if user.check_password(request.data.get('password')):
    update_last_login(user)
    login_user(user)
```

### 2. A02: Broken Access Control
```python
# ❌ Weak - Anyone can delete any student
@api_view(['DELETE'])
def delete_student(request, student_id):
    student = Student.objects.get(id=student_id)
    student.delete()

# ✅ Secure - Admin only
@api_view(['DELETE'])
@permission_classes([IsAdminUser])
def delete_student(request, student_id):
    student = Student.objects.get(id=student_id)
    student.delete()
```

### 3. A03: Injection
```python
# Already covered above - use ORM and parameterized queries
```

### 4. A04: Insecure Design
```python
# ✅ Use secure defaults
MIN_PASSWORD_LENGTH = 10
SECURE_TOKEN_LENGTH = 32
SESSION_TIMEOUT = 3600
```

---

## 📑 References

- [OWASP Top 10](https://owasp.org/Top10/)
- [Django Security](https://docs.djangoproject.com/en/5.2/topics/security/)
- [REST Framework Security](https://www.django-rest-framework.org/api-guide/authentication/)

---

**Last Updated**: January 30, 2025
