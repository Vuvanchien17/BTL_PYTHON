from django.db import models


class User(models.Model):
    class Role(models.IntegerChoices):
        STUDENT = 1, "student"
        TEACHER = 2, "teacher"

    email = models.CharField(max_length=50, unique=True, null=False, blank=False)
    password = models.CharField(max_length=100, null=False, blank=False)
    role = models.IntegerField(choices=Role.choices, null=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user"

    def __str__(self) -> str:
        return f"{self.email} ({self.get_role_display()})"
