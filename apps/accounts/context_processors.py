from .models import User


def claude_status(request):
    """모든 템플릿에 공유 Claude 인증 상태 주입"""
    return {
        'claude_configured': User.is_claude_configured(),
    }
