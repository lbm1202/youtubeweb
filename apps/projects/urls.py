from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    path('', views.project_list, name='list'),
    path('create/', views.project_create, name='create'),
    path('<int:project_id>/', views.project_detail, name='detail'),
    path('<int:project_id>/delete/', views.project_delete, name='delete'),
    path('<int:project_id>/browser/', views.file_browser, name='file_browser'),
    path('<int:project_id>/files/api/', views.file_tree_api, name='file_tree_api'),
    path('<int:project_id>/files/<path:file_path>', views.file_download, name='file_download'),
    path('<int:project_id>/view/<path:file_path>', views.file_view, name='file_view'),
    path('<int:project_id>/content/<path:file_path>', views.file_content_view, name='file_content'),
    path('<int:project_id>/capcut/<path:output_path>/download/', views.capcut_download, name='capcut_download'),
    path('<int:project_id>/storyboard/<path:output_path>/api/', views.storyboard_api, name='storyboard_api'),
    path('<int:project_id>/storyboard/<path:output_path>/', views.project_storyboard, name='storyboard'),
]
