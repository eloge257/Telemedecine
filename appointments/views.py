from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.utils import timezone
from .models import Appointment
from accounts.models import DoctorProfile

@login_required
def list_appointments(request):
    if request.user.role == 'doctor':
        appointments = Appointment.objects.filter(doctor__user=request.user).order_by('-scheduled_at')
    elif request.user.role == 'patient':
        appointments = Appointment.objects.filter(patient__user=request.user).order_by('-scheduled_at')
    else:
        appointments = Appointment.objects.none()
        
    return render(request, 'appointments/list.html', {'appointments': appointments})

@login_required
def doctor_appointments_view(request):
    if request.user.role != 'doctor':
        return redirect('accounts:dashboard')
        
    appointments = Appointment.objects.filter(doctor__user=request.user).order_by('-scheduled_at')
    return render(request, 'appointments/medecin_rdv.html', {'appointments': appointments})

import datetime
import uuid

@login_required
def book_appointment(request):
    doctors = DoctorProfile.objects.all()
    
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor_id')
        date = request.POST.get('date')
        time = request.POST.get('time')
        reason = request.POST.get('reason')
        
        doctor = get_object_or_404(DoctorProfile, id=doctor_id)
        
        # Combine date and time to datetime
        dt_str = f"{date} {time}"
        scheduled_at = datetime.datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
        
        # Generate a unique Jitsi room name
        unique_room = f"TeleMedConsultation-{uuid.uuid4().hex[:12]}"
        
        Appointment.objects.create(
            patient=request.user.patient_profile,
            doctor=doctor,
            scheduled_at=scheduled_at,
            reason_for_visit=reason,
            meeting_link=unique_room,
            status='pending',
        )
        messages.success(
            request,
            "Demande envoyée. Le médecin doit valider votre rendez-vous.",
        )
        return redirect('appointments:list')
        
    return render(request, 'appointments/book.html', {'doctors': doctors})

@login_required
@require_POST
def validate_appointment(request, appointment_id):
    """Le médecin valide une demande de rendez-vous."""
    if request.user.role != 'doctor':
        return redirect('accounts:dashboard')

    appointment = get_object_or_404(
        Appointment,
        id=appointment_id,
        doctor__user=request.user,
    )
    if appointment.status != 'pending':
        messages.warning(request, "Ce rendez-vous n'est plus en attente.")
        return redirect('appointments:doctor_appointments')

    appointment.status = 'confirmed'
    appointment.save(update_fields=['status', 'updated_at'])
    messages.success(request, "Rendez-vous validé. Le patient peut rejoindre la visio.")
    return redirect('appointments:doctor_appointments')


@login_required
@require_POST
def reject_appointment(request, appointment_id):
    """Le médecin refuse une demande de rendez-vous."""
    if request.user.role != 'doctor':
        return redirect('accounts:dashboard')

    appointment = get_object_or_404(
        Appointment,
        id=appointment_id,
        doctor__user=request.user,
    )
    if appointment.status != 'pending':
        messages.warning(request, "Ce rendez-vous n'est plus en attente.")
        return redirect('appointments:doctor_appointments')

    appointment.status = 'cancelled'
    appointment.save(update_fields=['status', 'updated_at'])
    messages.info(request, "Demande de rendez-vous refusée.")
    return redirect('appointments:doctor_appointments')


@login_required
def doctor_appointments_poll(request):
    """Liste JSON des RDV pour rafraîchissement temps réel (médecin)."""
    if request.user.role != 'doctor':
        return JsonResponse({'error': 'Accès refusé'}, status=403)

    appointments = Appointment.objects.filter(
        doctor__user=request.user
    ).select_related('patient__user').order_by('-created_at')

    data = []
    for appt in appointments:
        data.append({
            'id': appt.id,
            'patient_user_id': appt.patient.user.id,
            'patient_name': (
                f"{appt.patient.user.first_name} {appt.patient.user.last_name}".strip()
                or appt.patient.user.username
            ),
            'scheduled_at': timezone.localtime(appt.scheduled_at).strftime('%d/%m/%Y %H:%M'),
            'status': appt.status,
            'status_label': appt.get_status_display(),
            'reason': appt.reason_for_visit or '',
            'has_visio': bool(appt.meeting_link),
            'is_pending': appt.status == 'pending',
            'is_confirmed': appt.status == 'confirmed',
        })

    pending_count = sum(1 for a in data if a['is_pending'])
    return JsonResponse({'appointments': data, 'pending_count': pending_count})


@login_required
def patient_appointments_poll(request):
    """Liste JSON des RDV pour rafraîchissement temps réel (patient)."""
    if request.user.role != 'patient':
        return JsonResponse({'error': 'Accès refusé'}, status=403)

    appointments = Appointment.objects.filter(
        patient__user=request.user
    ).select_related('doctor__user').order_by('-created_at')

    data = []
    for appt in appointments:
        doctor_user = appt.doctor.user
        data.append({
            'id': appt.id,
            'doctor_name': (
                f"Dr. {doctor_user.last_name}".strip()
                if doctor_user.last_name
                else doctor_user.username
            ),
            'scheduled_at': timezone.localtime(appt.scheduled_at).strftime('%d/%m/%Y %H:%M'),
            'status': appt.status,
            'status_label': appt.get_status_display(),
            'is_confirmed': appt.status == 'confirmed',
            'has_visio': bool(appt.meeting_link),
            'doctor_user_id': doctor_user.id,
        })

    return JsonResponse({'appointments': data})


@login_required
def video_call_view(request, appointment_id):
    appointment = get_object_or_404(Appointment, id=appointment_id)

    if appointment.status != 'confirmed':
        messages.error(request, "La visio n'est disponible qu'après validation du rendez-vous.")
        return redirect('appointments:list')

    # Check permissions
    if request.user.role == 'doctor' and appointment.doctor.user != request.user:
        return redirect('accounts:dashboard')
    if request.user.role == 'patient' and appointment.patient.user != request.user:
        return redirect('accounts:dashboard')
        
    # Get the unique room name
    room_name = appointment.meeting_link
    if not room_name:
        # Fallback if an old appointment has no link
        room_name = f"TeleMedConsultation-{appointment.id}-{appointment.scheduled_at.strftime('%Y%m%d')}"
        
    # Determine display name for Jitsi
    if request.user.role == 'doctor':
        display_name = f"Dr. {request.user.last_name}"
    else:
        display_name = f"{request.user.first_name} {request.user.last_name}"
        
    return render(request, 'appointments/visio.html', {
        'appointment': appointment,
        'room_name': room_name,
        'display_name': display_name
    })
