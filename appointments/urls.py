from django.urls import path
from . import views

app_name = 'appointments'

urlpatterns = [
    path('', views.list_appointments, name='list'),
    path('book/', views.book_appointment, name='book'),
    path('doctor/', views.doctor_appointments_view, name='doctor_appointments'),
    path('doctor/poll/', views.doctor_appointments_poll, name='doctor_poll'),
    path('poll/', views.patient_appointments_poll, name='patient_poll'),
    path('<int:appointment_id>/validate/', views.validate_appointment, name='validate'),
    path('<int:appointment_id>/reject/', views.reject_appointment, name='reject'),
    path('visio/<int:appointment_id>/', views.video_call_view, name='visio'),
]
