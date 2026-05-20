from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import MedicalRecord, Prescription
from accounts.models import PatientProfile

@login_required
def list_records(request):
    if request.user.role == 'patient':
        records = MedicalRecord.objects.filter(patient__user=request.user).order_by('-created_at')
        prescriptions = Prescription.objects.filter(appointment__patient__user=request.user).order_by('-issued_at')
    elif request.user.role == 'doctor':
        # Doctors see records they created
        records = MedicalRecord.objects.filter(doctor__user=request.user).order_by('-created_at')
        prescriptions = Prescription.objects.filter(appointment__doctor__user=request.user).order_by('-issued_at')
    else:
        records = MedicalRecord.objects.none()
        prescriptions = Prescription.objects.none()
        
    return render(request, 'medical/records.html', {
        'records': records,
        'prescriptions': prescriptions
    })

@login_required
def doctor_prescriptions_view(request):
    if request.user.role != 'doctor':
        return redirect('accounts:dashboard')
        
    prescriptions = Prescription.objects.filter(appointment__doctor__user=request.user).order_by('-issued_at')
    return render(request, 'medical/medecin_ordonnances.html', {'prescriptions': prescriptions})
