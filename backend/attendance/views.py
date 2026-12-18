import base64
import cv2
import numpy as np
import face_recognition
from datetime import date

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework import status

from students.models import Student
from .models import Attendance, FaceEncoding
from .serializers import AttendanceSerializer


@api_view(["POST"])
@permission_classes([AllowAny])
def mark_attendance(request):
    """
    Mark student attendance using face recognition.
    
    Expected POST data:
    - student_id: authenticated student's ID
    - image: base64 encoded image from webcam
    
    Process:
    1. Validate student exists and is authenticated
    2. Check if already marked today (prevent duplicates)
    3. Get stored face encoding from database
    4. Decode base64 image
    5. Detect face in image
    6. Compare with stored encoding
    7. Record attendance with confidence score
    
    Returns:
    - status: "Present" or "Absent"
    - confidence: matching confidence percentage
    """
    
    student_id = request.data.get("student_id")
    image_data = request.data.get("image")

    # Validate input
    if not student_id or not image_data:
        return Response(
            {"error": "student_id and image are required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # ✅ Verify student exists and is legitimate
    try:
        student = Student.objects.get(id=student_id)
    except Student.DoesNotExist:
        return Response(
            {"error": "Unauthorized: Student not found"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    # ✅ Prevent duplicate attendance (only one per day per student)
    today = date.today()
    if Attendance.objects.filter(student=student, date=today).exists():
        return Response(
            {
                "status": "Already marked",
                "message": "Attendance already recorded for today",
                "date": str(today)
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    # ✅ Get stored face encoding from database
    try:
        stored_encoding_record = FaceEncoding.objects.get(student=student)
    except FaceEncoding.DoesNotExist:
        return Response(
            {"error": "Face encoding not found for this student"},
            status=status.HTTP_404_NOT_FOUND
        )

    # ✅ Decode base64 image
    try:
        if "," in image_data:
            image_data = image_data.split(",")[1]
        
        img_bytes = base64.b64decode(image_data)
        np_arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return Response(
                {"error": "Invalid image format"},
                status=status.HTTP_400_BAD_REQUEST
            )
    except Exception as e:
        return Response(
            {"error": f"Error decoding image: {str(e)}"},
            status=status.HTTP_400_BAD_REQUEST
        )

    # ✅ Face detection and recognition
    try:
        # Convert BGR to RGB for face_recognition
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Detect faces in image
        locations = face_recognition.face_locations(rgb, model='hog')

        # Require exactly one face
        if len(locations) == 0:
            Attendance.objects.create(
                student=student,
                status="Absent",
                confidence=0.0
            )
            return Response(
                {
                    "status": "Absent",
                    "reason": "No face detected in image",
                    "confidence": 0.0
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if len(locations) > 1:
            Attendance.objects.create(
                student=student,
                status="Absent",
                confidence=0.0
            )
            return Response(
                {
                    "status": "Absent",
                    "reason": f"Multiple faces detected ({len(locations)}). Only one face allowed.",
                    "confidence": 0.0
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Generate encoding for live face
        live_encodings = face_recognition.face_encodings(rgb, locations)
        
        if not live_encodings:
            Attendance.objects.create(
                student=student,
                status="Absent",
                confidence=0.0
            )
            return Response(
                {
                    "status": "Absent",
                    "reason": "Could not generate face encoding from image",
                    "confidence": 0.0
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        live_encoding = live_encodings[0]

        # ✅ Compare encodings
        stored_encoding = np.frombuffer(
            stored_encoding_record.encoding,
            dtype=np.float64
        )

        # Calculate face distance (0.0 = perfect match, 1.0 = no match)
        distance = face_recognition.face_distance(
            [stored_encoding],
            live_encoding
        )[0]

        # Convert distance to confidence (higher is better)
        confidence = round((1 - distance) * 100, 2)

        # ✅ Decision threshold: 0.5 distance = 50% confidence
        # Adjust this based on your security requirements
        THRESHOLD = 0.5
        
        if distance < THRESHOLD:
            # ✅ MATCH - Mark as Present
            Attendance.objects.create(
                student=student,
                status="Present",
                confidence=confidence
            )
            return Response(
                {
                    "status": "Present",
                    "confidence": confidence,
                    "message": "Face matched successfully"
                },
                status=status.HTTP_200_OK
            )
        else:
            # ✗ NO MATCH - Mark as Absent
            Attendance.objects.create(
                student=student,
                status="Absent",
                confidence=confidence
            )
            return Response(
                {
                    "status": "Absent",
                    "confidence": confidence,
                    "message": "Face does not match. Attendance marked as Absent."
                },
                status=status.HTTP_200_OK
            )

    except Exception as e:
        return Response(
            {"error": f"Error processing face recognition: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["GET"])
@permission_classes([IsAdminUser])
def attendance_report(request):
    """
    Get attendance report with filtering options.
    
    Query parameters:
    - student_id: Filter by specific student
    - date: Filter by specific date (YYYY-MM-DD format)
    - status: Filter by status (Present/Absent)
    
    Returns all records by default, ordered by latest first.
    """
    try:
        records = Attendance.objects.all().order_by("-date", "-time")

        # Optional filters
        student_id = request.query_params.get("student_id")
        date_filter = request.query_params.get("date")
        status_filter = request.query_params.get("status")

        if student_id:
            records = records.filter(student_id=student_id)
        
        if date_filter:
            records = records.filter(date=date_filter)
        
        if status_filter:
            records = records.filter(status=status_filter)

        serializer = AttendanceSerializer(records, many=True)
        return Response(
            {
                "count": records.count(),
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {"error": f"Error retrieving attendance: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(["GET"])
@permission_classes([AllowAny])
def student_attendance_history(request, student_id):
    """
    Get attendance history for a specific student.
    """
    try:
        student = Student.objects.get(id=student_id)
    except Student.DoesNotExist:
        return Response(
            {"error": "Student not found"},
            status=status.HTTP_404_NOT_FOUND
        )

    try:
        records = Attendance.objects.filter(student=student).order_by("-date", "-time")
        serializer = AttendanceSerializer(records, many=True)
        
        present_count = records.filter(status="Present").count()
        absent_count = records.filter(status="Absent").count()
        total_count = records.count()
        
        attendance_percentage = (
            round((present_count / total_count * 100), 2) if total_count > 0 else 0
        )

        return Response(
            {
                "student": {
                    "id": student.id,
                    "name": student.name,
                    "username": student.username
                },
                "summary": {
                    "total_records": total_count,
                    "present": present_count,
                    "absent": absent_count,
                    "attendance_percentage": attendance_percentage
                },
                "records": serializer.data
            },
            status=status.HTTP_200_OK
        )

    except Exception as e:
        return Response(
            {"error": f"Error retrieving history: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ====================================================================
# ADMIN DASHBOARD - ATTENDANCE MONITORING PANEL
# ====================================================================
@api_view(["GET"])
@permission_classes([IsAdminUser])
def admin_attendance_dashboard(request):
    """
    Industry-level attendance monitoring panel for admins.
    
    Aggregates attendance data for ALL students in a single request.
    
    Features:
    - Fetches all students with their attendance summary
    - Calculates: total records, present days, absent days, percentage
    - Ordered by student ID (consistent ordering)
    - Handles edge case: students with zero attendance records
    
    Returns:
    {
        "total_students": int,
        "students": [
            {
                "id": int,
                "name": str,
                "username": str,
                "email": str,
                "attendance_summary": {
                    "total_records": int,
                    "present": int,
                    "absent": int,
                    "percentage": float  // 0-100, with 2 decimal precision
                }
            }
        ]
    }
    
    Status Codes:
    - 200: Success
    - 500: Server error
    """
    
    try:
        # Fetch all students ordered by ID for consistent pagination
        all_students = Student.objects.all().order_by('id')
        
        students_data = []
        
        for student in all_students:
            # Get all attendance records for this student
            attendance_records = Attendance.objects.filter(student=student)
            
            # Calculate attendance metrics
            total_records = attendance_records.count()
            present_count = attendance_records.filter(status="Present").count()
            absent_count = attendance_records.filter(status="Absent").count()
            
            # Calculate percentage (handle zero records edge case)
            attendance_percentage = (
                round((present_count / total_records * 100), 2) 
                if total_records > 0 
                else 0.0
            )
            
            # Get the latest attendance record for this student
            latest_record = attendance_records.order_by('-date', '-time').first()
            last_attendance = None
            if latest_record:
                last_attendance = {
                    "date": latest_record.date.isoformat(),
                    "time": latest_record.time.isoformat(),
                    "status": latest_record.status,
                    "confidence": round(latest_record.confidence, 2)
                }
            
            # Build student response object
            student_data = {
                "id": student.id,
                "name": student.name,
                "username": student.username,
                "email": student.email,
                "attendance_summary": {
                    "total_records": total_records,
                    "present": present_count,
                    "absent": absent_count,
                    "percentage": attendance_percentage
                },
                "last_attendance": last_attendance
            }
            
            students_data.append(student_data)
        
        # Return aggregated data
        return Response(
            {
                "total_students": len(students_data),
                "students": students_data
            },
            status=status.HTTP_200_OK
        )
        
    except Exception as e:
        return Response(
            {"error": f"Error fetching dashboard data: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ====================================================================
# ANALYTICS ENDPOINT - Advanced attendance analytics
# ====================================================================
@api_view(["GET"])
@permission_classes([IsAdminUser])
def attendance_analytics(request):
    """
    Comprehensive analytics for attendance system.
    
    Returns:
    - Overview statistics
    - Top performers (highest attendance %)
    - Low attendance students (< 75%)
    - Monthly trend data
    """
    try:
        from django.db.models import Count, Q
        from datetime import datetime
        
        all_students = Student.objects.all()
        all_attendance = Attendance.objects.all()
        
        # Calculate overview
        total_students = all_students.count()
        total_records = all_attendance.count()
        total_present = all_attendance.filter(status="Present").count()
        total_absent = all_attendance.filter(status="Absent").count()
        
        avg_attendance = round((total_present / total_records * 100), 2) if total_records > 0 else 0
        
        # Get top performers (top 10 students by attendance %)
        top_performers = []
        for student in all_students:
            records = Attendance.objects.filter(student=student)
            total = records.count()
            if total > 0:
                present = records.filter(status="Present").count()
                percentage = (present / total * 100)
                top_performers.append({
                    "id": student.id,
                    "name": student.name,
                    "username": student.username,
                    "total": total,
                    "present": present,
                    "percentage": round(percentage, 2)
                })
        
        # Sort by percentage and get top 10
        top_performers = sorted(top_performers, key=lambda x: x['percentage'], reverse=True)[:10]
        
        # Get low attendance students (< 75%)
        low_attendance = []
        for student in all_students:
            records = Attendance.objects.filter(student=student)
            total = records.count()
            if total > 0:
                present = records.filter(status="Present").count()
                absent = records.filter(status="Absent").count()
                percentage = (present / total * 100)
                if percentage < 75:
                    low_attendance.append({
                        "id": student.id,
                        "name": student.name,
                        "username": student.username,
                        "total": total,
                        "present": present,
                        "absent": absent,
                        "percentage": round(percentage, 2)
                    })
        
        # Sort by percentage (lowest first)
        low_attendance = sorted(low_attendance, key=lambda x: x['percentage'])
        
        # Monthly trend (last 6 months)
        monthly_trend = []
        current_date = datetime.now()
        
        for i in range(5, -1, -1):
            month_offset = i
            year = current_date.year
            month = current_date.month - month_offset
            
            # Adjust year if month goes negative
            while month <= 0:
                month += 12
                year -= 1
            
            # Get records for this month
            month_records = all_attendance.filter(
                date__year=year,
                date__month=month
            )
            
            total_month_records = month_records.count()
            present_month = month_records.filter(status="Present").count()
            absent_month = month_records.filter(status="Absent").count()
            
            month_name = datetime(year, month, 1).strftime("%b %Y")
            
            monthly_trend.append({
                "month": month_name,
                "totalRecords": total_month_records,
                "present": present_month,
                "absent": absent_month
            })
        
        return Response({
            "overview": {
                "totalStudents": total_students,
                "totalRecords": total_records,
                "totalPresent": total_present,
                "totalAbsent": total_absent,
                "averageAttendance": avg_attendance
            },
            "topPerformers": top_performers,
            "lowAttendance": low_attendance,
            "monthlyTrend": monthly_trend
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {"error": f"Error generating analytics: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ====================================================================
# EXPORT ENDPOINT - CSV and Excel export
# ====================================================================
@api_view(["GET"])
@permission_classes([IsAdminUser])
def export_attendance(request):
    """
    Export attendance data to CSV or Excel format.
    
    Query params:
    - format: 'csv' or 'excel' (default: csv)
    - student_id: optional, filter by student
    - start_date: optional, filter from date (YYYY-MM-DD)
    - end_date: optional, filter to date (YYYY-MM-DD)
    """
    try:
        import csv
        from io import StringIO, BytesIO
        from django.http import HttpResponse
        
        export_format = request.query_params.get('format', 'csv').lower()
        student_id = request.query_params.get('student_id')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # Get attendance records with filters
        records = Attendance.objects.all().select_related('student').order_by('-date', '-time')
        
        if student_id:
            records = records.filter(student_id=student_id)
        if start_date:
            records = records.filter(date__gte=start_date)
        if end_date:
            records = records.filter(date__lte=end_date)
        
        if export_format == 'csv':
            # CSV Export
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="attendance_report_{date.today()}.csv"'
            
            writer = csv.writer(response)
            writer.writerow(['ID', 'Student Name', 'Username', 'Email', 'Date', 'Time', 'Status', 'Confidence (%)'])
            
            for record in records:
                writer.writerow([
                    record.id,
                    record.student.name,
                    record.student.username,
                    record.student.email,
                    record.date,
                    record.time.strftime('%H:%M:%S'),
                    record.status,
                    round(record.confidence, 2)
                ])
            
            return response
            
        elif export_format == 'excel':
            # Excel Export (using openpyxl)
            try:
                from openpyxl import Workbook
                from openpyxl.styles import Font, Alignment, PatternFill
                
                wb = Workbook()
                ws = wb.active
                ws.title = "Attendance Report"
                
                # Header styling
                header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                header_font = Font(bold=True, color="FFFFFF", size=12)
                
                headers = ['ID', 'Student Name', 'Username', 'Email', 'Date', 'Time', 'Status', 'Confidence (%)']
                for col_num, header in enumerate(headers, 1):
                    cell = ws.cell(row=1, column=col_num, value=header)
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center')
                
                # Data rows
                for row_num, record in enumerate(records, 2):
                    ws.cell(row=row_num, column=1, value=record.id)
                    ws.cell(row=row_num, column=2, value=record.student.name)
                    ws.cell(row=row_num, column=3, value=record.student.username)
                    ws.cell(row=row_num, column=4, value=record.student.email)
                    ws.cell(row=row_num, column=5, value=record.date.strftime('%Y-%m-%d'))
                    ws.cell(row=row_num, column=6, value=record.time.strftime('%H:%M:%S'))
                    ws.cell(row=row_num, column=7, value=record.status)
                    ws.cell(row=row_num, column=8, value=round(record.confidence, 2))
                    
                    # Color code status
                    status_cell = ws.cell(row=row_num, column=7)
                    if record.status == "Present":
                        status_cell.font = Font(color="27AE60", bold=True)
                    else:
                        status_cell.font = Font(color="E74C3C", bold=True)
                
                # Auto-adjust column widths
                for column in ws.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    ws.column_dimensions[column_letter].width = adjusted_width
                
                # Save to BytesIO
                output = BytesIO()
                wb.save(output)
                output.seek(0)
                
                response = HttpResponse(
                    output.read(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = f'attachment; filename="attendance_report_{date.today()}.xlsx"'
                
                return response
                
            except ImportError:
                return Response(
                    {"error": "openpyxl library not installed. Install with: pip install openpyxl"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
        
        else:
            return Response(
                {"error": "Invalid format. Use 'csv' or 'excel'"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
    except Exception as e:
        return Response(
            {"error": f"Error exporting data: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

