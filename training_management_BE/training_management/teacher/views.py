from rest_framework.decorators import api_view, permission_classes, authentication_classes, parser_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
import jwt
import os
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from rest_framework.parsers import MultiPartParser, FormParser

from user.models import User
from .models import Teacher
from course.models import Course
from notification.models import Notification
from enrollment.models import Enrollment
from course.serializer import CourseSerializer
from notification.serializer import NotificationSerializer
from django.db.models import Count, Q
from rest_framework import status
from grade.models import Grade
from grade.serializer import GradeSerializer
from student.models import Student
from student.serializer import StudentBriefSerializer


def _get_user_from_token(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return None, Response({'message': 'Authorization header missing or invalid'}, status=status.HTTP_401_UNAUTHORIZED)
    token = auth_header.split(' ')[1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        if payload.get('type') != 'access':
            return None, Response({'message': 'Invalid token type'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return None, Response({'message': 'Token has expired'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return None, Response({'message': 'Invalid token'}, status=status.HTTP_401_UNAUTHORIZED)

    user = User.objects.filter(id=payload.get('user_id')).first()
    if not user:
        return None, Response({'message': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    return user, None


@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def list_my_courses(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can view courses'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    qs = (
        Course.objects
        .filter(teacher=teacher_profile)
        .annotate(
            students_count=Count(
                'enrollments__student',
                filter=Q(enrollments__status=Enrollment.Status.ENROLLED),
                distinct=True,
            )
        )
        .order_by('code')
    )
    data = CourseSerializer(qs, many=True).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def list_my_notifications(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can view notifications'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    qs = Notification.objects.filter(teacher=teacher_profile).order_by('-date')
    data = NotificationSerializer(qs, many=True).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def my_stats(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can view stats'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    courses = Course.objects.filter(teacher=teacher_profile)
    total_classes = courses.count()
    # total unique students across teacher's courses
    total_students = Enrollment.objects.filter(course__in=courses).values_list('student_id', flat=True).distinct().count()
    total_notifications = Notification.objects.filter(teacher=teacher_profile).count()

    return Response({
        'total_classes': total_classes,
        'total_students': total_students,
        'total_notifications': total_notifications,
    }, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
def create_course(request, teacher_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can create courses'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile or teacher_profile.id != teacher_id:
        return Response({'message': 'Teacher profile mismatch'}, status=status.HTTP_403_FORBIDDEN)

    body = request.data or {}
    name = (body.get('name') or '').strip()
    credits = body.get('credits')
    semester = (body.get('semester') or '').strip()
    schedule = (body.get('schedule') or '').strip()
    room = (body.get('room') or '').strip()

    if not name or not credits or not semester or not schedule or not room:
        return Response({'message': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)

    # generate code from uppercase initials of words in name
    words = [w for w in name.replace('-', ' ').replace('_', ' ').split() if w]
    initials = ''.join(w[0] for w in words if w and w[0].isalpha()).upper()
    base_code = initials or 'COURSE'
    code = base_code
    suffix = 1
    while Course.objects.filter(code=code).exists():
        suffix += 1
        code = f"{base_code}{suffix}"

    course = Course.objects.create(
        code=code,
        name=name,
        credits=int(credits),
        teacher=teacher_profile,
        schedule=schedule,
        semester=semester,
        room=room,
    )

    # Return created course serialized (students_count will be 0 initially)
    data = CourseSerializer(course).data
    return Response(data, status=status.HTTP_201_CREATED)


@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
@authentication_classes([])
def update_course(request, course_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can update courses'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        course = Course.objects.get(id=course_id, teacher=teacher_profile)
    except Course.DoesNotExist:
        return Response({'message': 'Course not found'}, status=status.HTTP_404_NOT_FOUND)

    body = request.data or {}
    # Update only provided fields; ignore unknowns
    updatable_fields = ["name", "credits", "semester", "schedule", "room"]
    for field in updatable_fields:
        if field in body and body.get(field) is not None:
            setattr(course, field, int(body[field]) if field == "credits" else body[field])

    # If name changed, regenerate code from uppercase initials and ensure uniqueness
    if "name" in body and (body.get("name") or "").strip():
        words = [w for w in course.name.replace('-', ' ').replace('_', ' ').split() if w]
        initials = ''.join(w[0] for w in words if w and w[0].isalpha()).upper()
        base_code = initials or 'COURSE'
        code = base_code
        suffix = 1
        while Course.objects.filter(code=code).exclude(id=course.id).exists():
            suffix += 1
            code = f"{base_code}{suffix}"
        course.code = code

    course.save()

    data = CourseSerializer(course).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["DELETE"])
@permission_classes([AllowAny])
@authentication_classes([])
def delete_course(request, course_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can delete courses'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        course = Course.objects.get(id=course_id, teacher=teacher_profile)
    except Course.DoesNotExist:
        return Response({'message': 'Course not found'}, status=status.HTTP_404_NOT_FOUND)

    course.delete()
    return Response({'message': 'Deleted'}, status=status.HTTP_200_OK)


@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def list_my_grades(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can view grades'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    courses = Course.objects.filter(teacher=teacher_profile)
    grades_qs = Grade.objects.filter(course__in=courses)
    data = GradeSerializer(grades_qs, many=True).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["POST"]) 
@permission_classes([AllowAny])
@authentication_classes([])
def save_grade(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can save grades'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    body = request.data or {}
    student_id = body.get('student_id') or body.get('student')
    course_id = body.get('course_id') or body.get('course')
    midterm = body.get('midterm')
    final = body.get('final')
    letter_grade = body.get('letter_grade')

    if student_id is None or course_id is None or midterm is None or final is None:
        return Response({'message': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)

    # ensure course belongs to this teacher
    try:
        course = Course.objects.get(id=course_id, teacher=teacher_profile)
    except Course.DoesNotExist:
        return Response({'message': 'Course not found or not owned by teacher'}, status=status.HTTP_404_NOT_FOUND)

    try:
        student = Student.objects.get(id=student_id)
    except Student.DoesNotExist:
        return Response({'message': 'Student not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        mid = float(midterm)
        fin = float(final)
    except (ValueError, TypeError):
        return Response({'message': 'Invalid score values'}, status=status.HTTP_400_BAD_REQUEST)

    total = round((mid + fin) / 2.0, 1)

    # Optional simple letter grade mapping if not provided
    if not letter_grade:
        if total >= 8.5:
            letter_grade = 'A'
        elif total >= 7.0:
            letter_grade = 'B'
        elif total >= 5.5:
            letter_grade = 'C'
        elif total >= 4.0:
            letter_grade = 'D'
        else:
            letter_grade = 'F'

    grade, _created = Grade.objects.update_or_create(
        student=student,
        course=course,
        defaults={
            'midterm': mid,
            'final': fin,
            'total': total,
            'letter_grade': letter_grade,
        }
    )

    data = GradeSerializer(grade).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
def create_notification(request):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can create notifications'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    body = request.data or {}
    title = (body.get('title') or '').strip()
    content = (body.get('content') or '').strip()
    course_id = body.get('course_id') or body.get('course') or body.get('courseId')

    if not title or not content or not course_id:
        return Response({'message': 'Missing required fields'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        course = Course.objects.get(id=course_id, teacher=teacher_profile)
    except Course.DoesNotExist:
        return Response({'message': 'Course not found or not owned by teacher'}, status=status.HTTP_404_NOT_FOUND)

    notif = Notification.objects.create(
        title=title,
        content=content,
        course=course,
        teacher=teacher_profile,
    )

    data = NotificationSerializer(notif).data
    return Response(data, status=status.HTTP_201_CREATED)


@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
@authentication_classes([])
def update_notification(request, notif_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can update notifications'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        notif = Notification.objects.get(id=notif_id, teacher=teacher_profile)
    except Notification.DoesNotExist:
        return Response({'message': 'Notification not found'}, status=status.HTTP_404_NOT_FOUND)

    body = request.data or {}
    title = body.get('title')
    content = body.get('content')

    # Only update provided fields: title and content
    if title is not None:
        notif.title = (str(title) or '').strip()
    if content is not None:
        notif.content = (str(content) or '').strip()

    notif.save()

    data = NotificationSerializer(notif).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["DELETE"])
@permission_classes([AllowAny])
@authentication_classes([])
def delete_notification(request, notif_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can delete notifications'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile:
        return Response({'message': 'Teacher profile not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        notif = Notification.objects.get(id=notif_id, teacher=teacher_profile)
    except Notification.DoesNotExist:
        return Response({'message': 'Notification not found'}, status=status.HTTP_404_NOT_FOUND)

    notif.delete()
    return Response({'message': 'Deleted'}, status=status.HTTP_200_OK)


@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
@authentication_classes([])
def update_profile(request, teacher_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can update profile'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile or teacher_profile.id != teacher_id:
        return Response({'message': 'Teacher profile mismatch'}, status=status.HTTP_403_FORBIDDEN)

    body = request.data or {}
    name = body.get('name')
    email = body.get('email')
    department = body.get('department')

    if name is not None:
        teacher_profile.name = str(name).strip()
    if email is not None:
        teacher_profile.email = str(email).strip()
    if department is not None:
        teacher_profile.department = str(department).strip()

    teacher_profile.save()

    data = {
        'id': teacher_profile.id,
        'name': teacher_profile.name,
        'email': teacher_profile.email,
        'department': teacher_profile.department,
        'avatar_url': teacher_profile.avatar_url,
    }
    return Response(data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@parser_classes([MultiPartParser, FormParser])
def upload_avatar(request, teacher_id: int):
    user, error = _get_user_from_token(request)
    if error:
        return error
    if user.role != 1:
        return Response({'message': 'Only teachers can upload avatar'}, status=status.HTTP_403_FORBIDDEN)

    teacher_profile = getattr(user, 'teacher_profile', None)
    if not teacher_profile or teacher_profile.id != teacher_id:
        return Response({'message': 'Teacher profile mismatch'}, status=status.HTTP_403_FORBIDDEN)

    file = request.FILES.get('avatar') or request.FILES.get('file')
    if not file:
        return Response({'message': 'No file uploaded'}, status=status.HTTP_400_BAD_REQUEST)

    # save to MEDIA_ROOT/avatars/teacher_<id>_<filename>
    folder = os.path.join(settings.MEDIA_ROOT, 'avatars')
    os.makedirs(folder, exist_ok=True)
    filename = f"teacher_{teacher_profile.id}_{file.name}"
    path = os.path.join('avatars', filename)
    # stream-save using storage to avoid loading entire file into memory
    saved_path = default_storage.save(path, file)

    # update avatar_url to absolute media URL
    relative_url = settings.MEDIA_URL + saved_path.replace('\\', '/')
    absolute_url = request.build_absolute_uri(relative_url)
    teacher_profile.avatar_url = absolute_url
    teacher_profile.save()

    return Response({
        'avatar_url': teacher_profile.avatar_url
    }, status=status.HTTP_200_OK)