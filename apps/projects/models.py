from django.db import models
from django.conf import settings


class Channel(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    config_md = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Project(models.Model):
    STATUS_CHOICES = [
        ('created', '생성됨'),
        ('in_progress', '진행중'),
        ('completed', '완료'),
        ('failed', '실패'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    channel = models.ForeignKey(Channel, null=True, blank=True, on_delete=models.SET_NULL)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    slug = models.SlugField()
    script = models.TextField(blank=True)
    elevenlabs_voice = models.ForeignKey(
        'accounts.ElevenLabsVoice', null=True, blank=True,
        on_delete=models.SET_NULL,
    )
    elevenlabs_model = models.ForeignKey(
        'accounts.ElevenLabsModel', null=True, blank=True,
        on_delete=models.SET_NULL,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = [('user', 'title')]

    def __str__(self):
        return self.title
