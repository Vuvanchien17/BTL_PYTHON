from django.urls import path
from . import views


urlpatterns = [
    path('update/', views.update_profile, name='update_profile'),
    path('list/', views.list_students, name='list_students'),
    path('avatar/<int:student_id>/', views.upload_avatar, name='upload_avatar'),
]