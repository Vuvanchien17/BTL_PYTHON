from rest_framework import serializers

from .models import Teacher


class TeacherSerializer(serializers.ModelSerializer):
    class Meta:
        model = Teacher
        fields = [
            'id',
            'name',
            'email',
            'department',
            'avatar_url',
            'user',
        ]
        read_only_fields = ['id']


