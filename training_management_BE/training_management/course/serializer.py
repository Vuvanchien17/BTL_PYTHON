from rest_framework import serializers

from .models import Course
from enrollment.models import Enrollment
from student.serializer import StudentBriefSerializer


class CourseSerializer(serializers.ModelSerializer):
    teacher_name = serializers.CharField(source='teacher.name', read_only=True)
    students_count = serializers.SerializerMethodField(read_only=True)
    students = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id',
            'code',
            'name',
            'credits',
            'teacher',
            'teacher_name',
            'schedule',
            'semester',
            'room',
            'students',
            'students_count',
        ]
        read_only_fields = ['id']

    def get_students_count(self, obj):
        # Prefer annotated field if provided by view to avoid extra queries
        annotated = getattr(obj, 'students_count', None)
        if isinstance(annotated, int):
            return annotated
        # Fallback: count unique students with active enrollments for this course
        return (
            Enrollment.objects
            .filter(course=obj, status=Enrollment.Status.ENROLLED)
            .values('student_id')
            .distinct()
            .count()
        )

    def get_students(self, obj):
        # Return list of enrolled students as objects
        qs = (
            Enrollment.objects
            .filter(course=obj, status=Enrollment.Status.ENROLLED)
            .select_related('student')
            .values_list('student', flat=True)
            .distinct()
        )
        # Fetch students and serialize
        from student.models import Student
        students = Student.objects.filter(id__in=list(qs))
        return StudentBriefSerializer(students, many=True).data


