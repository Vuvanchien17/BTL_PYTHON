from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
import jwt

from user.models import User
from course.models import Course
from enrollment.models import Enrollment


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
def enroll_course(request):
    # --- Lấy token từ header ---
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return Response({"message": "Authorization header missing or invalid"}, status=status.HTTP_401_UNAUTHORIZED)

    token = auth_header.split(" ")[1]

    # --- Xác thực token (đồng bộ với MeView) ---
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "access":
            return Response({"message": "Invalid token type"}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return Response({"message": "Token has expired"}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return Response({"message": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)

    # --- Lấy user ---
    user = User.objects.filter(id=payload.get("user_id")).first()
    if not user:
        return Response({"message": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    # Chỉ sinh viên (role = 1) mới được đăng ký
    if user.role != 2:
        return Response({"message": "Only students can enroll"}, status=status.HTTP_403_FORBIDDEN)

    student_profile = getattr(user, "student_profile", None)
    if not student_profile:
        return Response({"error": "Không tìm thấy thông tin sinh viên"}, status=status.HTTP_400_BAD_REQUEST)

    # --- Kiểm tra dữ liệu gửi lên ---
    course_id = request.data.get("course_id")
    if not course_id:
        return Response({"error": "Thiếu course_id"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "Môn học không tồn tại"}, status=status.HTTP_404_NOT_FOUND)

    # --- Kiểm tra trùng đăng ký ---
    if Enrollment.objects.filter(student=student_profile, course=course).exists():
        return Response({"error": "Đã đăng ký môn học này rồi"}, status=status.HTTP_400_BAD_REQUEST)

    Enrollment.objects.create(student=student_profile, course=course)
    return Response({"message": "Đăng ký thành công!"}, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
def drop_course(request):
    # --- Lấy token từ header ---
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return Response({"message": "Authorization header missing or invalid"}, status=status.HTTP_401_UNAUTHORIZED)
    
    token = auth_header.split(" ")[1]

    # --- Xác thực token (đồng bộ với MeView) ---
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        if payload.get("type") != "access":
            return Response({"message": "Invalid token type"}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return Response({"message": "Token has expired"}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return Response({"message": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)
    
    # --- Lấy user ---
    user = User.objects.filter(id=payload.get("user_id")).first()
    if not user:
        return Response({"message": "User not found"}, status=status.HTTP_404_NOT_FOUND)
    
    # Chỉ sinh viên (role = 2) mới được hủy đăng ký
    if user.role != 2:
        return Response({"message": "Only students can drop courses"}, status=status.HTTP_403_FORBIDDEN)
    
    student_profile = getattr(user, "student_profile", None)
    if not student_profile:
        return Response({"error": "Không tìm thấy thông tin sinh viên"}, status=status.HTTP_400_BAD_REQUEST)
    
    # --- Kiểm tra dữ liệu gửi lên ---
    course_id = request.data.get("course_id")
    if not course_id:
        return Response({"error": "Thiếu course_id"}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        course = Course.objects.get(id=course_id)
    except Course.DoesNotExist:
        return Response({"error": "Môn học không tồn tại"}, status=status.HTTP_404_NOT_FOUND)


    Enrollment.objects.filter(student=student_profile, course=course).delete()
    return Response({"message": "Hủy đăng ký thành công!"}, status=status.HTTP_200_OK)
