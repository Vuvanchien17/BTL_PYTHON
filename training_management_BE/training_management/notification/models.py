from django.db import models

class Notification(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    course = models.ForeignKey(
        'course.Course',
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    teacher = models.ForeignKey(
        'teacher.Teacher',
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    date = models.DateTimeField(null=True, blank=True, auto_now_add=True)

    class Meta:
        db_table = 'notification'

    def __str__(self) -> str:
        return self.title
