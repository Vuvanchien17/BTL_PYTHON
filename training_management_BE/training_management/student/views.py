from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes, authentication_classes, parser_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings
import jwt
from django.db import transaction
from rest_framework.parsers import MultiPartParser, FormParser
from django.core.files.storage import default_storage
from django.conf import settings as dj_settings
import os

from .serializer import StudentProfileSerializer, StudentBriefSerializer
from .models import Student
from user.models import User


@api_view(["PUT", "PATCH"])
@permission_classes([AllowAny])
@authentication_classes([])
def update_profile(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return Response({'message': 'Authorization header missing or invalid'}, status=status.HTTP_401_UNAUTHORIZED)

    token = auth_header.split(' ')[1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        if payload.get('type') != 'access':
            return Response({'message': 'Invalid token type'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return Response({'message': 'Token has expired'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return Response({'message': 'Invalid token'}, status=status.HTTP_401_UNAUTHORIZED)

    user = User.objects.filter(id=payload.get('user_id')).first()
    if not user:
        return Response({'message': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

    if user.role != 2:
        return Response({'message': 'Only students can update profile'}, status=status.HTTP_403_FORBIDDEN)

    if not hasattr(user, 'student_profile') or user.student_profile is None:
        return Response({'message': 'Student profile not found'}, status=status.HTTP_404_NOT_FOUND)

    student: Student = user.student_profile

    serializer = StudentProfileSerializer(student, data=request.data, partial=(request.method == 'PATCH'))
    if serializer.is_valid():
        with transaction.atomic():
            new_email = serializer.validated_data.get('email')
            if new_email and new_email != user.email:
                # ensure email uniqueness across users
                if User.objects.exclude(id=user.id).filter(email=new_email).exists():
                    return Response({'email': ['Email đã tồn tại']}, status=status.HTTP_400_BAD_REQUEST)
                user.email = new_email
                user.save(update_fields=['email'])

            serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["GET"])
@permission_classes([AllowAny])
@authentication_classes([])
def list_students(request):
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return Response({'message': 'Authorization header missing or invalid'}, status=status.HTTP_401_UNAUTHORIZED)

    token = auth_header.split(' ')[1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        if payload.get('type') != 'access':
            return Response({'message': 'Invalid token type'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return Response({'message': 'Token has expired'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return Response({'message': 'Invalid token'}, status=status.HTTP_401_UNAUTHORIZED)

    students = Student.objects.all().order_by('mssv')
    data = StudentBriefSerializer(students, many=True).data
    return Response(data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@authentication_classes([])
@parser_classes([MultiPartParser, FormParser])
def upload_avatar(request, student_id: int):
    # auth like others
    auth_header = request.headers.get('Authorization')
    if not auth_header or not auth_header.startswith('Bearer '):
        return Response({'message': 'Authorization header missing or invalid'}, status=status.HTTP_401_UNAUTHORIZED)

    token = auth_header.split(' ')[1]
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
        if payload.get('type') != 'access':
            return Response({'message': 'Invalid token type'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.ExpiredSignatureError:
        return Response({'message': 'Token has expired'}, status=status.HTTP_401_UNAUTHORIZED)
    except jwt.InvalidTokenError:
        return Response({'message': 'Invalid token'}, status=status.HTTP_401_UNAUTHORIZED)

    user = User.objects.filter(id=payload.get('user_id')).first()
    if not user:
        return Response({'message': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    if user.role != 2:
        return Response({'message': 'Only students can upload avatar'}, status=status.HTTP_403_FORBIDDEN)

    student = getattr(user, 'student_profile', None)
    if not student or student.id != student_id:
        return Response({'message': 'Student profile mismatch'}, status=status.HTTP_403_FORBIDDEN)

    file = request.FILES.get('avatar') or request.FILES.get('file')
    if not file:
        return Response({'message': 'No file uploaded'}, status=status.HTTP_400_BAD_REQUEST)

    folder = os.path.join(dj_settings.MEDIA_ROOT, 'avatars')
    os.makedirs(folder, exist_ok=True)
    filename = f"student_{student.id}_{file.name}"
    path = os.path.join('avatars', filename)
    saved_path = default_storage.save(path, file)

    relative_url = dj_settings.MEDIA_URL + saved_path.replace('\\', '/')
    absolute_url = request.build_absolute_uri(relative_url)
    student.avatar_url = absolute_url
    student.save(update_fields=['avatar_url'])

    return Response({'avatar_url': student.avatar_url}, status=status.HTTP_200_OK)
