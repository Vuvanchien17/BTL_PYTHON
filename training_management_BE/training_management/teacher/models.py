from django.db import models

class Teacher(models.Model):
    name = models.CharField(max_length=50)
    email = models.CharField(max_length=50, unique=True, null=True, blank=True)
    department = models.CharField(max_length=50)
    avatar_url = models.TextField(null=True, blank=True)
    user = models.OneToOneField(
        'user.User',
        on_delete=models.CASCADE,
        related_name='teacher_profile'
    )

    class Meta:
        db_table = 'teacher'

    def __str__(self) -> str:
        return self.name
