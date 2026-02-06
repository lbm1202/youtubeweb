from django.contrib import admin
from .models import Project, Channel


@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'channel', 'status', 'created_at')
    list_filter = ('status', 'channel')
    prepopulated_fields = {'slug': ('title',)}
