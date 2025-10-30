from rest_framework import serializers

from .models import Enrollment


class EnrollmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Enrollment
        fields = [
            'id',
            'student',
            'course',
            'semester',
            'status',
            'registered_at',
        ]
        read_only_fields = ['id', 'registered_at']


