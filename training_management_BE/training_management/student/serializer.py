from rest_framework import serializers

from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'id',
            'mssv',
            'name',
            'email',
            'dob',
            'class_name',
            'major',
            'course',
            'avatar_url',
            'password',
            'user',
        ]
        read_only_fields = ['id']
        extra_kwargs = {
            'password': {'write_only': True},
        }

class StudentBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'id',
            'mssv',
            'name',
            'email',
            'dob',
            'class_name',
            'major',
            'course',
            'avatar_url',
        ]

class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = [
            'name',
            'email',
            'dob',
            'class_name',
            'major',
            'course',
            'avatar_url',
        ]



