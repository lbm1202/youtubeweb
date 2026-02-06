from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    path('<int:project_id>/', views.chat_room, name='room'),
    path('<int:conversation_id>/send/', views.send_message, name='send'),
    path('<int:conversation_id>/poll/', views.poll_messages, name='poll'),
    path('<int:conversation_id>/stop/', views.stop_message, name='stop'),
    path('sidebar-status/', views.sidebar_status, name='sidebar_status'),
]
