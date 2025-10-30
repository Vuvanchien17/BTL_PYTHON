from rest_framework import serializers

from .models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id',
            'title',
            'content',
            'course',
            'teacher',
            'date',
        ]
        read_only_fields = ['id', 'date']


