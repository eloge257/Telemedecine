from django.urls import path
from . import views

app_name = 'medical'

urlpatterns = [
    path('', views.list_records, name='list'),
    path('prescriptions/', views.doctor_prescriptions_view, name='doctor_prescriptions'),
]
