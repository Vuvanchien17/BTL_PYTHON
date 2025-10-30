from django.db import models

class Student(models.Model):
    mssv = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=50)
    email = models.CharField(max_length=50, unique=True, null=True, blank=True)
    dob = models.DateTimeField(null=True, blank=True)
    class_name = models.CharField(max_length=50, null=True, blank=True, db_column='class')
    major = models.CharField(max_length=50)
    course = models.CharField(max_length=50, null=True, blank=True)
    avatar_url = models.TextField(null=True, blank=True)
    password = models.TextField(null=True, blank=True)
    user = models.OneToOneField(
        'user.User',
        on_delete=models.CASCADE,
        related_name='student_profile'
    )

    class Meta:
        db_table = 'student'

    def __str__(self) -> str:
        return f"{self.mssv} - {self.name}"
