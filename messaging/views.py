from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import Conversation, Message
from accounts.models import DoctorProfile, PatientProfile, CustomUser
from appointments.models import Appointment


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _get_contacts(user):
    """Contacts avec qui l'utilisateur peut discuter (via rendez-vous)."""
    if user.role == 'doctor':
        appointments = Appointment.objects.filter(doctor__user=user)
        seen = set()
        contacts = []
        for appt in appointments:
            patient_user = appt.patient.user
            if patient_user.pk not in seen:
                seen.add(patient_user.pk)
                contacts.append(patient_user)
        return sorted(contacts, key=lambda u: (u.last_name, u.first_name, u.username))
    if user.role == 'patient':
        appointments = Appointment.objects.filter(patient__user=user)
        seen = set()
        contacts = []
        for appt in appointments:
            doctor_user = appt.doctor.user
            if doctor_user.pk not in seen:
                seen.add(doctor_user.pk)
                contacts.append(doctor_user)
        return sorted(contacts, key=lambda u: (u.last_name, u.first_name, u.username))
    return []


def _total_unread(user):
    doctor, patient = _get_user_profile(user)
    if doctor:
        qs = Conversation.objects.filter(doctor=doctor)
    elif patient:
        qs = Conversation.objects.filter(patient=patient)
    else:
        return 0
    return sum(conv.unread_count_for(user) for conv in qs)


def _get_user_profile(user):
    """Retourne (doctor_profile_or_None, patient_profile_or_None)."""
    doctor = None
    patient = None
    if user.role == 'doctor':
        try:
            doctor = user.doctor_profile
        except DoctorProfile.DoesNotExist:
            pass
    elif user.role == 'patient':
        try:
            patient = user.patient_profile
        except PatientProfile.DoesNotExist:
            pass
    return doctor, patient


# ---------------------------------------------------------------------------
# Boîte de réception
# ---------------------------------------------------------------------------

@login_required
def inbox_view(request):
    """Liste toutes les conversations de l'utilisateur connecté."""
    user = request.user
    doctor, patient = _get_user_profile(user)

    if doctor:
        conversations = Conversation.objects.filter(doctor=doctor).order_by('-updated_at')
    elif patient:
        conversations = Conversation.objects.filter(patient=patient).order_by('-updated_at')
    else:
        conversations = Conversation.objects.none()

    # Annoter chaque conversation avec le nombre de messages non lus
    conv_data = []
    total_unread = 0
    for conv in conversations:
        unread = conv.unread_count_for(user)
        total_unread += unread
        conv_data.append({
            'conversation': conv,
            'unread': unread,
            'other': conv.get_other_participant(user),
            'last_message': conv.last_message,
        })

    return render(request, 'messaging/inbox.html', {
        'conv_data': conv_data,
        'total_unread': total_unread,
    })


@login_required
def contacts_view(request):
    """Liste des médecins/patients avec qui démarrer une conversation."""
    user = request.user
    if user.role not in ('doctor', 'patient'):
        return redirect('accounts:dashboard')

    contacts = _get_contacts(user)
    return render(request, 'messaging/contacts.html', {
        'contacts': contacts,
    })


# ---------------------------------------------------------------------------
# Conversation individuelle
# ---------------------------------------------------------------------------

@login_required
def conversation_view(request, pk):
    """Affiche les messages d'une conversation."""
    conversation = get_object_or_404(Conversation, pk=pk)
    user = request.user

    # Vérifier que l'utilisateur fait partie de la conversation
    if user.role == 'doctor':
        if not hasattr(user, 'doctor_profile') or conversation.doctor != user.doctor_profile:
            return redirect('messaging:inbox')
    elif user.role == 'patient':
        if not hasattr(user, 'patient_profile') or conversation.patient != user.patient_profile:
            return redirect('messaging:inbox')
    else:
        return redirect('accounts:dashboard')

    # Marquer tous les messages non lus (envoyés par l'autre) comme lus
    conversation.messages.filter(is_read=False).exclude(sender=user).update(is_read=True)

    messages_qs = conversation.messages.order_by('sent_at')
    other_user = conversation.get_other_participant(user)

    return render(request, 'messaging/conversation.html', {
        'conversation': conversation,
        'messages': messages_qs,
        'other_user': other_user,
    })


# ---------------------------------------------------------------------------
# Envoyer un message (POST)
# ---------------------------------------------------------------------------

@login_required
@require_POST
def send_message(request, pk):
    """Envoie un message dans une conversation."""
    conversation = get_object_or_404(Conversation, pk=pk)
    user = request.user

    # Vérifier les droits
    if user.role == 'doctor':
        if not hasattr(user, 'doctor_profile') or conversation.doctor != user.doctor_profile:
            return JsonResponse({'error': 'Accès refusé'}, status=403)
    elif user.role == 'patient':
        if not hasattr(user, 'patient_profile') or conversation.patient != user.patient_profile:
            return JsonResponse({'error': 'Accès refusé'}, status=403)
    else:
        return JsonResponse({'error': 'Accès refusé'}, status=403)

    content = request.POST.get('content', '').strip()
    if not content:
        return JsonResponse({'error': 'Le message est vide'}, status=400)

    msg = Message.objects.create(
        conversation=conversation,
        sender=user,
        content=content,
    )

    # Mettre à jour le timestamp de la conversation
    conversation.updated_at = timezone.now()
    conversation.save(update_fields=['updated_at'])

    return JsonResponse({
        'id': msg.id,
        'content': msg.content,
        'sender_name': f"{user.first_name} {user.last_name}".strip() or user.username,
        'sent_at': msg.sent_at.strftime('%H:%M'),
        'is_mine': True,
    })


# ---------------------------------------------------------------------------
# Polling AJAX : nouveaux messages
# ---------------------------------------------------------------------------

@login_required
def get_new_messages(request, pk):
    """Retourne les messages postérieurs à last_id (pour polling)."""
    conversation = get_object_or_404(Conversation, pk=pk)
    user = request.user

    # Vérifier les droits
    if user.role == 'doctor':
        if not hasattr(user, 'doctor_profile') or conversation.doctor != user.doctor_profile:
            return JsonResponse({'error': 'Accès refusé'}, status=403)
    elif user.role == 'patient':
        if not hasattr(user, 'patient_profile') or conversation.patient != user.patient_profile:
            return JsonResponse({'error': 'Accès refusé'}, status=403)

    last_id = int(request.GET.get('last_id', 0))
    new_msgs = conversation.messages.filter(id__gt=last_id).order_by('sent_at')

    # Marquer les messages reçus comme lus
    new_msgs.filter(is_read=False).exclude(sender=user).update(is_read=True)

    data = []
    for msg in new_msgs:
        data.append({
            'id': msg.id,
            'content': msg.content,
            'sender_name': f"{msg.sender.first_name} {msg.sender.last_name}".strip() or msg.sender.username,
            'sent_at': msg.sent_at.strftime('%H:%M'),
            'is_mine': msg.sender == user,
        })

    return JsonResponse({'messages': data})


# ---------------------------------------------------------------------------
# Démarrer / reprendre une conversation
# ---------------------------------------------------------------------------

@login_required
def start_conversation(request, user_id):
    """
    Démarre ou retrouve une conversation entre l'utilisateur courant
    et la cible identifiée par user_id.
    """
    target_user = get_object_or_404(CustomUser, pk=user_id)
    current_user = request.user

    if current_user.role == 'doctor' and target_user.role == 'patient':
        doctor = get_object_or_404(DoctorProfile, user=current_user)
        patient = get_object_or_404(PatientProfile, user=target_user)
    elif current_user.role == 'patient' and target_user.role == 'doctor':
        doctor = get_object_or_404(DoctorProfile, user=target_user)
        patient = get_object_or_404(PatientProfile, user=current_user)
    else:
        return redirect('messaging:inbox')

    conversation, _ = Conversation.objects.get_or_create(
        doctor=doctor,
        patient=patient,
    )
    return redirect('messaging:conversation', pk=conversation.pk)
