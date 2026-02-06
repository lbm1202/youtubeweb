from django.db import models
from apps.projects.models import Project


class Conversation(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    claude_session_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Conversation #{self.id} - {self.project.title}"


class Message(models.Model):
    ROLE_CHOICES = [
        ('user', '사용자'),
        ('assistant', '어시스턴트'),
    ]
    STATUS_CHOICES = [
        ('completed', '완료'),
        ('processing', '처리중'),
        ('failed', '실패'),
        ('stopped', '중단됨'),
    ]

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='completed')
    duration_ms = models.PositiveIntegerField(null=True, blank=True, help_text='응답 소요시간 (밀리초)')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"[{self.role}] {self.content[:50]}"
