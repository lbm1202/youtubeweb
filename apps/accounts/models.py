from django.contrib.auth.models import AbstractUser
from django.db import models

PLAN_BASIC = 'basic'
PLAN_PRO = 'pro'
PLAN_MAX = 'max'
PLAN_CHOICES = [
    (PLAN_BASIC, 'Basic'),
    (PLAN_PRO, 'Pro'),
    (PLAN_MAX, 'Max'),
]
PLAN_LIMITS = {PLAN_BASIC: 1, PLAN_PRO: 3, PLAN_MAX: 5}


class User(AbstractUser):
    ACTIVITY_HIDDEN = 'hidden'
    ACTIVITY_SUMMARY = 'summary'
    ACTIVITY_DETAILED = 'detailed'
    ACTIVITY_DISPLAY_CHOICES = [
        (ACTIVITY_HIDDEN, '안보기'),
        (ACTIVITY_SUMMARY, '축약'),
        (ACTIVITY_DETAILED, '상세히 보기'),
    ]

    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default=PLAN_BASIC)
    activity_display = models.CharField(
        max_length=10,
        choices=ACTIVITY_DISPLAY_CHOICES,
        default=ACTIVITY_SUMMARY,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def concurrent_limit(self):
        if self.is_superuser:
            return float('inf')
        return PLAN_LIMITS.get(self.plan, 1)

    @staticmethod
    def is_claude_configured():
        """공유 관리자 Claude 계정이 인증되어 있는지 확인"""
        import json
        try:
            config = SiteConfig.load()
            if not config.claude_oauth_token:
                return False
            data = json.loads(config.claude_oauth_token)
            return bool(data.get('claudeAiOauth', {}).get('accessToken'))
        except (json.JSONDecodeError, Exception):
            return False

    class Meta:
        db_table = 'accounts_user'


class SiteConfig(models.Model):
    """사이트 전역 설정 (싱글톤)"""
    elevenlabs_api_key = models.CharField(max_length=100, blank=True)
    claude_oauth_token = models.TextField(blank=True)
    whisk_cookies = models.TextField(
        blank=True,
        help_text='whisk-cookies.json 내용 (JSON 형식)',
    )

    class Meta:
        db_table = 'accounts_siteconfig'

    def __str__(self):
        return 'SiteConfig'

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ElevenLabsVoice(models.Model):
    """관리자가 관리하는 ElevenLabs 보이스 목록"""
    voice_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.voice_id})"


class ElevenLabsModel(models.Model):
    """관리자가 관리하는 ElevenLabs 모델 목록"""
    model_id = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=100)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.model_id})"

    def save(self, *args, **kwargs):
        if self.is_default:
            ElevenLabsModel.objects.filter(is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)
