from django.db import models

class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=50)
    credits = models.IntegerField()
    teacher = models.ForeignKey(
        'teacher.Teacher',
        on_delete=models.PROTECT,
        related_name='courses'
    )
    schedule = models.CharField(max_length=100, null=True, blank=True)
    semester = models.CharField(max_length=20, null=True, blank=True)
    room = models.CharField(max_length=20, null=True, blank=True)

    class Meta:
        db_table = 'course'

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"
