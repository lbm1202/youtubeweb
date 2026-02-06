from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, SiteConfig, ElevenLabsVoice, ElevenLabsModel


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'plan', 'is_staff', 'is_superuser', 'created_at')
    list_filter = ('plan', 'is_staff', 'is_superuser')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('플랜', {'fields': ('plan',)}),
    )


@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ('elevenlabs_api_key', 'has_whisk_cookies')

    def has_whisk_cookies(self, obj):
        return bool(obj.whisk_cookies)
    has_whisk_cookies.boolean = True
    has_whisk_cookies.short_description = 'Whisk 쿠키'

    def has_add_permission(self, request):
        return not SiteConfig.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ElevenLabsVoice)
class ElevenLabsVoiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'voice_id', 'created_at')
    search_fields = ('name', 'voice_id')


@admin.register(ElevenLabsModel)
class ElevenLabsModelAdmin(admin.ModelAdmin):
    list_display = ('name', 'model_id', 'is_default', 'created_at')
    list_filter = ('is_default',)
    search_fields = ('name', 'model_id')
