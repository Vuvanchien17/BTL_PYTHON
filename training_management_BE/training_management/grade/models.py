from django.db import models

class Grade(models.Model):
    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='grades'
    )
    course = models.ForeignKey(
        'course.Course',
        on_delete=models.CASCADE,
        related_name='grades'
    )
    midterm = models.FloatField()
    final = models.FloatField()
    total = models.FloatField()
    letter_grade = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'grade'
        unique_together = ('student', 'course')

    def __str__(self) -> str:
        return f"{self.student_id}-{self.course_id}: {self.total} ({self.letter_grade or ''})"
