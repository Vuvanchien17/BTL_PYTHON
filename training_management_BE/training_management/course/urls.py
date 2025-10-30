from django.urls import path
from . import views

urlpatterns = [
    path('enroll/', views.enroll_course, name='enroll-course'),
    path('drop/', views.drop_course, name='drop-course'),
]