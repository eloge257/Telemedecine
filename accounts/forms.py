from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction
from .models import CustomUser, PatientProfile, DoctorProfile

class PatientRegistrationForm(UserCreationForm):
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    phone_number = forms.CharField(required=False)
    
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'first_name', 'last_name', 'email', 'phone_number')

    @transaction.atomic
    def save(self):
        user = super().save(commit=False)
        user.role = 'patient'
        user.save()
        PatientProfile.objects.create(user=user)
        return user


class DoctorRegistrationForm(UserCreationForm):
    first_name = forms.CharField(required=True)
    last_name = forms.CharField(required=True)
    phone_number = forms.CharField(required=False)
    license_number = forms.CharField(required=True)
    specialty = forms.CharField(required=True)
    
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = ('username', 'first_name', 'last_name', 'email', 'phone_number')

    @transaction.atomic
    def save(self):
        user = super().save(commit=False)
        user.role = 'doctor'
        user.save()
        DoctorProfile.objects.create(
            user=user,
            license_number=self.cleaned_data.get('license_number'),
            specialty=self.cleaned_data.get('specialty')
        )
        return user
