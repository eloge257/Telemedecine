from django.contrib import admin
from .models import Conversation, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('sender', 'sent_at', 'is_read')
    fields = ('sender', 'content', 'sent_at', 'is_read')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'doctor', 'patient', 'created_at', 'updated_at')
    list_filter = ('doctor', 'patient')
    inlines = [MessageInline]


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'sender', 'sent_at', 'is_read')
    list_filter = ('is_read', 'sender')
    search_fields = ('content', 'sender__username')
