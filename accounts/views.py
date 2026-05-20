from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from .forms import PatientRegistrationForm, DoctorRegistrationForm
from django.contrib import messages

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('accounts:dashboard')
        else:
            messages.error(request, "Identifiants invalides.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})

def register_view(request):
    role = request.GET.get('role', 'patient')
    
    if request.method == 'POST':
        if role == 'doctor':
            form = DoctorRegistrationForm(request.POST)
        else:
            form = PatientRegistrationForm(request.POST)
            
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Compte {role} créé avec succès !")
            return redirect('accounts:dashboard')
        else:
            messages.error(request, "Erreur lors de l'inscription. Vérifiez les champs.")
    else:
        if role == 'doctor':
            form = DoctorRegistrationForm()
        else:
            form = PatientRegistrationForm()
            
    return render(request, 'accounts/register.html', {'form': form, 'role': role})

@login_required
def dashboard_view(request):
    if request.user.role == 'doctor':
        return render(request, 'accounts/dashboard_doctor.html')
    elif request.user.role == 'patient':
        return render(request, 'accounts/dashboard_patient.html')
    else:
        # admin or other
        return render(request, 'accounts/dashboard_admin.html')

@login_required
def doctor_patients_view(request):
    if request.user.role != 'doctor':
        return redirect('accounts:dashboard')
    
    # Get patients who have had appointments with this doctor
    from appointments.models import Appointment
    appointments = Appointment.objects.filter(doctor__user=request.user)
    patients = set(app.patient for app in appointments)
    
    return render(request, 'accounts/medecin_patients.html', {'patients': patients})

def logout_view(request):
    logout(request)
    messages.success(request, "Vous êtes déconnecté.")
    return redirect('home')
