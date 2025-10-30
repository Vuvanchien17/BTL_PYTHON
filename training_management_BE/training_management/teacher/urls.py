from django.urls import path
from . import views

urlpatterns = [
    path('courses', views.list_my_courses, name='teacher_courses'),
    path('notifications', views.list_my_notifications, name='teacher_notifications'),
    path('notifications/create', views.create_notification, name='teacher_create_notification'),
    path('notifications/update/<int:notif_id>', views.update_notification, name='teacher_update_notification'),
    path('notifications/delete/<int:notif_id>', views.delete_notification, name='teacher_delete_notification'),
    path('profile/update/<int:teacher_id>', views.update_profile, name='teacher_update_profile'),
    path('profile/avatar/<int:teacher_id>', views.upload_avatar, name='teacher_upload_avatar'),
    path('stats', views.my_stats, name='teacher_stats'),
    path('grades', views.list_my_grades, name='teacher_grades'),
    path('grades/save', views.save_grade, name='teacher_save_grade'),
    path('courses/create/<int:teacher_id>', views.create_course, name='teacher_create_course'),
    path('courses/update/<int:course_id>', views.update_course, name='teacher_update_course'),
    path('courses/delete/<int:course_id>', views.delete_course, name='teacher_delete_course'),
]


