"""
Student Model for AI Face Recognition Attendance System

This module defines the Student model with proper validation,
password hashing, and professional field management.
"""

from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.core.exceptions import ValidationError
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class StudentManager(models.Manager):
    """Custom manager for Student model with utility methods"""
    
    def create_student(self, username, password, name, email, face_image=None):
        """
        Create a new student with validated data
        
        Args:
            username (str): Unique username
            password (str): Plain text password (will be hashed)
            name (str): Student's full name
            email (str): Student's email address
            face_image: Student's face image file
            
        Returns:
            Student: Created student instance
            
        Raises:
            ValidationError: If validation fails
        """
        # Validate input
        if not username or len(username) < 3:
            raise ValidationError("Username must be at least 3 characters long")
        if not password or len(password) < 6:
            raise ValidationError("Password must be at least 6 characters long")
        if not name or len(name) < 2:
            raise ValidationError("Name must be at least 2 characters long")
        if not email or '@' not in email:
            raise ValidationError("Please provide a valid email address")
        
        # Check for duplicate username
        if self.filter(username=username).exists():
            raise ValidationError("Username already exists")
        
        # Create student
        student = self.create(username=username, name=name, email=email)
        student.set_password(password)  # Hash password
        if face_image:
            student.face_image = face_image
        student.save()
        
        logger.info(f"New student created: {username}")
        return student


class Student(models.Model):
    """
    Student Model
    
    Represents a student in the attendance system with secure password
    management and face recognition capabilities.
    """
    
    # Basic Information
    username = models.CharField(
        max_length=50,
        unique=True,
        help_text="Unique identifier for the student"
    )
    password = models.CharField(
        max_length=255,
        help_text="Hashed password"
    )
    name = models.CharField(
        max_length=100,
        help_text="Student's full name"
    )
    email = models.EmailField(
        unique=True,
        help_text="Student's email address"
    )
    
    # Face Recognition
    face_image = models.ImageField(
        upload_to="faces/",
        null=True,
        blank=True,
        help_text="Student's face image for recognition"
    )
    face_encoding = models.TextField(
        null=True,
        blank=True,
        help_text="Serialized face encoding vector"
    )
    
    # Metadata
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Student creation timestamp"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Last update timestamp"
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether student account is active"
    )
    last_login = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Last login timestamp"
    )
    
    # Custom manager
    objects = StudentManager()
    
    class Meta:
        db_table = "students"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['username']),
            models.Index(fields=['email']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = "Student"
        verbose_name_plural = "Students"
    
    def set_password(self, raw_password):
        """Hash and set password securely"""
        if not raw_password:
            raise ValidationError("Password cannot be empty")
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        """Verify password against hash"""
        return check_password(raw_password, self.password)
    
    def save(self, *args, **kwargs):
        """Save student instance with proper validation"""
        # Only hash password if not already hashed
        if self.password and not self.password.startswith("pbkdf2_"):
            self.set_password(self.password)
        
        # Validate email uniqueness before save
        if Student.objects.filter(email=self.email).exclude(pk=self.pk).exists():
            raise ValidationError(f"Email {self.email} is already in use")
        
        super().save(*args, **kwargs)
    
    def update_last_login(self):
        """Update last login timestamp"""
        self.last_login = timezone.now()
        self.save(update_fields=['last_login'])
    
    def __str__(self):
        return f"{self.name} ({self.username})"
    
    def __repr__(self):
        return f"<Student: {self.username}>"


class SignupVerificationCode(models.Model):
    ACCOUNT_TYPES = [
        ("student", "Student"),
        ("admin", "Admin"),
    ]

    account_type = models.CharField(max_length=10, choices=ACCOUNT_TYPES)
    email_hash = models.CharField(max_length=64)
    encoded_code = models.CharField(max_length=128)
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["account_type", "email_hash"],
                name="signup_code_account_email_uniq",
            )
        ]

