from django.db import models
from accounts.models import PatientProfile, DoctorProfile
from appointments.models import Appointment

class MedicalRecord(models.Model):
    patient = models.ForeignKey(PatientProfile, on_delete=models.CASCADE, related_name='medical_records')
    doctor = models.ForeignKey(DoctorProfile, on_delete=models.SET_NULL, null=True, related_name='patient_records')
    diagnosis = models.TextField()
    treatment_plan = models.TextField()
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Record for {self.patient.user.username} by {self.doctor.user.username if self.doctor else 'Unknown'}"


class Prescription(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name='prescription')
    medications = models.TextField()
    instructions = models.TextField()
    issued_at = models.DateTimeField(auto_now_add=True)
    pdf_file = models.FileField(upload_to='prescriptions/', blank=True, null=True)

    def __str__(self):
        return f"Prescription for Appointment {self.appointment.id}"
