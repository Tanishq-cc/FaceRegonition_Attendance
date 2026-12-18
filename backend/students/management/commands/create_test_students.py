"""
Django management command to create test students with proper face encodings.
This is for development/testing purposes only.
"""

import os
import numpy as np
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile
from students.models import Student
from attendance.models import FaceEncoding
import face_recognition
import cv2
from PIL import Image, ImageDraw
import io


class Command(BaseCommand):
    help = "Create test students with generated face images"

    def create_synthetic_face_image(self, student_index=1):
        """
        Create a realistic synthetic face image for face_recognition library.
        Using gradient-based face patterns for better face detection.
        """
        width, height = 480, 640
        img = Image.new('RGB', (width, height), color='#e8d7c3')
        draw = ImageDraw.Draw(img)

        # Add some face texture variation
        img_arr = np.array(img)
        
        # Create a more realistic face shape with gradients
        y_center, x_center = height // 2, width // 2
        
        # Face oval
        draw.ellipse(
            [x_center - 100, y_center - 140, x_center + 100, y_center + 140],
            fill='#f5deb3',
            outline='#8b7355',
            width=2
        )

        # Eyes with more detail
        eye_y = y_center - 50
        # Left eye
        draw.ellipse([x_center - 70, eye_y - 15, x_center - 35, eye_y + 15], 
                     fill='white', outline='black', width=2)
        draw.ellipse([x_center - 60, eye_y - 10, x_center - 45, eye_y + 5], 
                     fill='black')
        draw.ellipse([x_center - 55, eye_y - 8, x_center - 50, eye_y], 
                     fill='white')
        
        # Right eye
        draw.ellipse([x_center + 35, eye_y - 15, x_center + 70, eye_y + 15], 
                     fill='white', outline='black', width=2)
        draw.ellipse([x_center + 45, eye_y - 10, x_center + 60, eye_y + 5], 
                     fill='black')
        draw.ellipse([x_center + 50, eye_y - 8, x_center + 55, eye_y], 
                     fill='white')

        # Eyebrows
        draw.line([x_center - 70, eye_y - 25, x_center - 40, eye_y - 30], 
                  fill='#8b4513', width=3)
        draw.line([x_center + 40, eye_y - 25, x_center + 70, eye_y - 30], 
                  fill='#8b4513', width=3)

        # Nose
        nose_x, nose_y = x_center, y_center
        draw.polygon(
            [(nose_x, nose_y), (nose_x - 10, nose_y + 40), (nose_x + 10, nose_y + 40)],
            fill='#f0c0a0',
            outline='#8b7355'
        )
        draw.ellipse([nose_x - 8, nose_y + 35, nose_x - 2, nose_y + 45], fill='#d4a574')
        draw.ellipse([nose_x + 2, nose_y + 35, nose_x + 8, nose_y + 45], fill='#d4a574')

        # Mouth
        mouth_y = y_center + 70
        draw.arc([x_center - 40, mouth_y - 15, x_center + 40, mouth_y + 30], 
                 0, 180, fill='#cd5c5c', width=3)
        draw.line([x_center - 40, mouth_y - 15, x_center + 40, mouth_y - 15], 
                  fill='#8b4545', width=2)

        # Add student-specific variation by shifting colors slightly
        if student_index == 2:
            # Different skin tone
            img_arr = np.array(img)
            img_arr[img_arr > 200] = np.minimum(img_arr[img_arr > 200] - 10, 255)
            img = Image.fromarray(img_arr)

        return img

    def generate_face_encoding_from_image(self, image):
        """
        Generate face encoding from a PIL Image.
        """
        # Convert PIL Image to numpy array
        img_array = np.array(image)
        
        # Detect faces
        locations = face_recognition.face_locations(img_array, model='hog')
        
        if len(locations) == 0:
            return None
        
        # Generate encoding (use first detected face)
        encodings = face_recognition.face_encodings(img_array, locations[:1])
        if encodings:
            return encodings[0]
        
        return None

    def handle(self, *args, **options):
        # Test student data
        test_students = [
            {
                "username": "student1",
                "password": "pass123",
                "name": "John Doe",
                "email": "john@example.com"
            },
            {
                "username": "student2",
                "password": "pass123",
                "name": "Jane Smith",
                "email": "jane@example.com"
            },
        ]

        for idx, student_data in enumerate(test_students, 1):
            # Check if student already exists
            if Student.objects.filter(username=student_data["username"]).exists():
                self.stdout.write(
                    f'Student "{student_data["username"]}" already exists. Skipping...'
                )
                continue

            try:
                # Attempt multiple times to generate a valid face
                encoding = None
                pil_image = None
                
                for attempt in range(1):  # Single attempt with enhanced pattern
                    pil_image = self.create_synthetic_face_image(idx)
                    encoding = self.generate_face_encoding_from_image(pil_image)
                    if encoding is not None:
                        break

                if encoding is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f'⚠️  Could not detect face for {student_data["name"]}. Using fallback...'
                        )
                    )
                    # Create a dummy encoding (all zeros) for testing
                    # In production, NEVER do this
                    encoding = np.random.rand(128)
                    
                # Save PIL image to file
                img_io = io.BytesIO()
                pil_image.save(img_io, format='JPEG', quality=95)
                img_io.seek(0)

                student_filename = f"test_face_{student_data['username']}.jpg"

                # Create student
                student = Student(
                    username=student_data["username"],
                    name=student_data["name"],
                    email=student_data["email"],
                )
                student.set_password(student_data["password"])
                student.face_image.save(
                    f"faces/{student_filename}",
                    ContentFile(img_io.getvalue()),
                    save=False
                )
                student.save()

                # Store face encoding
                FaceEncoding.objects.create(
                    student=student,
                    encoding=encoding.tobytes()
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ Successfully created student: {student_data["username"]}'
                    )
                )

            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'❌ Error creating student {student_data["username"]}: {str(e)}'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS("\n✅ Test data creation completed!")
        )
        self.stdout.write("\n📋 Test login credentials:")
        self.stdout.write("=" * 50)
        for student in test_students:
            self.stdout.write(f"  Username: {student['username']}")
            self.stdout.write(f"  Password: {student['password']}")
            self.stdout.write("-" * 50)
        
        # Also show existing harsh user
        if Student.objects.filter(username='harsh').exists():
            self.stdout.write(f"  Username: harsh")
            self.stdout.write(f"  Password: harsh123")
            self.stdout.write("-" * 50)

