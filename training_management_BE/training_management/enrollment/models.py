from django.db import models

class Enrollment(models.Model):
    class Status(models.TextChoices):
        ENROLLED = 'enrolled', 'enrolled'
        DROPPED = 'dropped', 'dropped'

    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    course = models.ForeignKey(
        'course.Course',
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    semester = models.CharField(max_length=20, null=True, blank=True)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.ENROLLED)
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'enrollment'
        unique_together = ('student', 'course', 'semester')

    def __str__(self) -> str:
        return f"{self.student_id}-{self.course_id}-{self.semester} ({self.status})"
