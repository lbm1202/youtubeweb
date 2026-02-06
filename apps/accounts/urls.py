from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import views

app_name = 'accounts'

urlpatterns = [
    path('signup/', views.signup, name='signup'),
    path('login/', LoginView.as_view(template_name='accounts/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('claude-auth/', views.claude_auth, name='claude_auth'),
    path('claude-auth/check/', views.claude_auth_check, name='claude_auth_check'),
    path('settings/', views.user_settings, name='settings'),
    path('admin/api-keys/', views.admin_api_keys, name='admin_api_keys'),
    path('voices/add/', views.voice_add, name='voice_add'),
    path('voices/<int:pk>/delete/', views.voice_delete, name='voice_delete'),
    path('models/add/', views.model_add, name='model_add'),
    path('models/<int:pk>/delete/', views.model_delete, name='model_delete'),
    path('disconnect-claude/', views.disconnect_claude, name='disconnect_claude'),
    path('reset-workspace/', views.reset_workspace, name='reset_workspace'),
]
