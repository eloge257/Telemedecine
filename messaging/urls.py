from django.urls import path
from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.inbox_view, name='inbox'),
    path('contacts/', views.contacts_view, name='contacts'),
    path('start/<int:user_id>/', views.start_conversation, name='start_conversation'),
    path('<int:pk>/', views.conversation_view, name='conversation'),
    path('<int:pk>/send/', views.send_message, name='send_message'),
    path('<int:pk>/poll/', views.get_new_messages, name='poll'),
]
