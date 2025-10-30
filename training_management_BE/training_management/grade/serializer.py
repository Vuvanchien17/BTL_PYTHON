from rest_framework import serializers

from .models import Grade


class GradeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Grade
        fields = [
            'id',
            'student',
            'course',
            'midterm',
            'final',
            'total',
            'letter_grade',
        ]
        read_only_fields = ['id']


