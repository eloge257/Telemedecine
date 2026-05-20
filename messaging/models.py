from django.db import models
from accounts.models import CustomUser, DoctorProfile, PatientProfile
from appointments.models import Appointment


class Conversation(models.Model):
    """
    Représente un fil de discussion entre un médecin et un patient.
    Peut être liée optionnellement à un rendez-vous.
    """
    doctor = models.ForeignKey(
        DoctorProfile,
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Médecin'
    )
    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='conversations',
        verbose_name='Patient'
    )
    appointment = models.ForeignKey(
        Appointment,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='conversations',
        verbose_name='Rendez-vous lié'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        unique_together = ('doctor', 'patient')
        verbose_name = 'Conversation'
        verbose_name_plural = 'Conversations'

    def __str__(self):
        return f"Conv. {self.doctor} ↔ {self.patient}"

    def get_other_participant(self, user):
        """Retourne le nom de l'autre participant."""
        if user == self.doctor.user:
            return self.patient.user
        return self.doctor.user

    def unread_count_for(self, user):
        """Nombre de messages non lus pour cet utilisateur."""
        return self.messages.filter(is_read=False).exclude(sender=user).count()

    @property
    def last_message(self):
        return self.messages.order_by('-sent_at').first()


class Message(models.Model):
    """
    Un message dans une conversation.
    """
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Conversation'
    )
    sender = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='Expéditeur'
    )
    content = models.TextField(verbose_name='Contenu')
    sent_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, verbose_name='Lu')

    class Meta:
        ordering = ['sent_at']
        verbose_name = 'Message'
        verbose_name_plural = 'Messages'

    def __str__(self):
        return f"Msg de {self.sender.username} dans Conv.{self.conversation.id} à {self.sent_at:%H:%M}"
