from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.response import Response
from .serializers import LoginSerializer
from user.models import User
from rest_framework import status
from django.conf import settings
import jwt
from datetime import datetime, timedelta, timezone
from student.serializer import StudentSerializer
from teacher.serializer import TeacherSerializer
from rest_framework.permissions import AllowAny
from course.models import Course
from course.serializer import CourseSerializer
from grade.models import Grade
from grade.serializer import GradeSerializer
from enrollment.models import Enrollment
from enrollment.serializer import EnrollmentSerializer
from notification.models import Notification
from notification.serializer import NotificationSerializer

# Create your views here.
# POST /api/authen/login
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        print(serializer)
        print(request.data);
        # serializer.is_valid(raise_exception=True)
        # return Response(serializer.data)
        if (serializer.is_valid()):
            email = serializer.validated_data.get('email')
            password = serializer.validated_data.get('password')

            try:
                user = User.objects.get(email=email, password=password)
                now = datetime.now(timezone.utc)
                payload = {
                    'user_id': user.id,
                    'email': user.email,
                    'role': user.role,
                    'type': 'access',
                    'iat': int(now.timestamp()),
                    'exp': int((now + timedelta(hours=24)).timestamp()),
                }
                token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
                refresh_payload = {
                    'user_id': user.id,
                    'email': user.email,
                    'role': user.role,
                    'type': 'refresh',
                    'iat': int(now.timestamp()),
                    'exp': int((now + timedelta(days=7)).timestamp()),
                }
                refresh_token = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm='HS256')
                response_body = {
                    'message': 'Login successful',
                    'user_id': user.id,
                    'email': user.email,
                    'role': user.role,
                    'access_token': token,
                    'token_type': 'Bearer',
                    'refresh_token': refresh_token,
                }
                # Attach profile info depending on role

                return Response(response_body, status=status.HTTP_200_OK)
            except User.DoesNotExist:
                return Response({
                    'message': 'Invalid credentials',
                    'status': 'error'
                }, status=status.HTTP_401_UNAUTHORIZED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class MeView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    def get(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return Response({'message': 'Authorization header missing or invalid'}, status=status.HTTP_401_UNAUTHORIZED)

        token = auth_header.split(' ')[1]
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            if payload.get('type') != 'access':
                return Response({'message': 'Invalid token type'}, status=status.HTTP_401_UNAUTHORIZED)

            user_id = payload.get('user_id')
            user = User.objects.filter(id=user_id).first()
            if not user:
                return Response({'message': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

            response_body = {}

            # Note: Role.STUDENT = 1, Role.TEACHER = 2 (see user.models)
            if (user.role == 2):
                # student
                if hasattr(user, 'student_profile') and user.student_profile is not None:
                    student = user.student_profile
                    response_body['student'] = StudentSerializer(student).data

                    # student-specific data
                    grades_qs = Grade.objects.filter(student=student)
                    enrollments_qs = Enrollment.objects.filter(student=student)

                    # Notifications from courses that the student is enrolled in
                    notifications_qs = Notification.objects.filter(
                        course__enrollments__student=student
                    ).distinct().order_by('-date')

                    response_body['grades'] = GradeSerializer(grades_qs, many=True).data
                    response_body['enrollments'] = EnrollmentSerializer(enrollments_qs, many=True).data
                    # Return all courses so FE can show available ones to register
                    response_body['courses'] = CourseSerializer(Course.objects.all(), many=True).data
                    response_body['notifications'] = NotificationSerializer(notifications_qs, many=True).data
            elif (user.role == 1):
                # teacher
                if hasattr(user, 'teacher_profile') and user.teacher_profile is not None:
                    response_body['teacher'] = TeacherSerializer(user.teacher_profile).data

            return Response(response_body, status=status.HTTP_200_OK)
        except jwt.ExpiredSignatureError:
            return Response({'message': 'Token has expired'}, status=status.HTTP_401_UNAUTHORIZED)
        except jwt.InvalidTokenError:
            return Response({'message': 'Invalid token'}, status=status.HTTP_401_UNAUTHORIZED)