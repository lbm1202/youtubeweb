from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.conf import settings
from apps.projects.models import Project
from apps.projects.views import _find_storyboards, _find_capcut_projects
from .models import Conversation, Message
from .services.claude_process import ClaudeProcessManager


@login_required
def chat_room(request, project_id):
    project = get_object_or_404(Project, id=project_id, user=request.user)
    conversation, _ = Conversation.objects.get_or_create(project=project)
    chat_messages = conversation.messages.all()
    # 스토리보드 탐지 (현재 프로젝트 것만)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
    storyboards = _find_storyboards(workspace, project_id, project_slug=project.slug) if workspace.exists() else []
    capcut_projects = _find_capcut_projects(workspace, project_id, project_slug=project.slug) if workspace.exists() else []
    # 실행중인 프로젝트 ID (사이드바 인디케이터용)
    running_conv_ids = ClaudeProcessManager.get_running_conversation_ids(request.user.id)
    running_project_ids = set(
        Conversation.objects.filter(id__in=running_conv_ids).values_list('project_id', flat=True)
    ) if running_conv_ids else set()
    return render(request, 'chat/room.html', {
        'project': project,
        'conversation': conversation,
        'chat_messages': chat_messages,
        'storyboards': storyboards,
        'capcut_projects': capcut_projects,
        'running_project_ids': running_project_ids,
    })


@login_required
@require_POST
def send_message(request, conversation_id):
    conversation = get_object_or_404(
        Conversation, id=conversation_id, project__user=request.user
    )
    content = request.POST.get('content', '').strip()
    if not content:
        return JsonResponse({'error': '메시지를 입력하세요'}, status=400)

    # 같은 대화에서 이미 처리중인 프로세스가 있으면 중단 (끼워넣기)
    stopped_messages = []
    if ClaudeProcessManager.is_running(request.user.id, conversation.id):
        ClaudeProcessManager.stop_process(request.user.id, conversation.id)
        processing_msgs = conversation.messages.filter(status='processing')
        stopped_messages = list(processing_msgs.values('id'))
        processing_msgs.update(status='stopped')
    else:
        # 다른 대화의 프로세스는 유지 — 플랜 제한 체크
        running_count = ClaudeProcessManager.count_running(request.user.id)
        if running_count >= request.user.concurrent_limit:
            return JsonResponse({
                'error': f'동시 채팅 제한에 도달했습니다. (현재 플랜: {request.user.get_plan_display()}, 최대 {int(request.user.concurrent_limit)}개)',
            }, status=429)

    # 유저 메시지 저장
    user_msg = Message.objects.create(
        conversation=conversation,
        role='user',
        content=content,
    )

    # Claude Code 프로세스 시작 (백그라운드)
    assistant_msg = ClaudeProcessManager.run_message(
        user=request.user,
        conversation=conversation,
        message_text=content,
    )

    return JsonResponse({
        'user_message': {
            'id': user_msg.id,
            'role': 'user',
            'content': user_msg.content,
        },
        'assistant_message': {
            'id': assistant_msg.id,
            'role': 'assistant',
            'content': '',
            'status': 'processing',
        },
        'stopped_messages': stopped_messages,
    })


@login_required
def poll_messages(request, conversation_id):
    conversation = get_object_or_404(
        Conversation, id=conversation_id, project__user=request.user
    )
    after_id = request.GET.get('after', 0)
    try:
        after_id = int(after_id)
    except (ValueError, TypeError):
        after_id = 0

    msg_fields = ('id', 'role', 'content', 'status', 'duration_ms', 'created_at')
    messages = conversation.messages.filter(id__gt=after_id).values(*msg_fields)

    # processing 상태의 메시지도 포함 (업데이트된 content 반영)
    processing = conversation.messages.filter(status='processing').values(
        'id', 'role', 'content', 'status'
    )

    # 실시간 활동 상태 (유저 설정 반영)
    activity_level = request.user.activity_display
    activity = ClaudeProcessManager.get_activity(request.user.id, conversation.id, level=activity_level)

    # 프로세스 실행 여부 (race condition 방지: processing 쿼리와 별도로 확인)
    is_running = ClaudeProcessManager.is_running(request.user.id, conversation.id)

    # 사이드바 인디케이터용: 실행중인 프로젝트 ID 목록
    running_conv_ids = ClaudeProcessManager.get_running_conversation_ids(request.user.id)
    running_project_ids = list(
        Conversation.objects.filter(id__in=running_conv_ids).values_list('project_id', flat=True)
    ) if running_conv_ids else []

    # 고아 메시지 복구: 프로세스가 없는데 processing 메시지가 남아있으면 완료 처리
    if not is_running and processing.exists():
        conversation.messages.filter(status='processing').update(status='completed')
        # 갱신된 데이터로 재조회
        processing = conversation.messages.filter(status='processing').values(
            'id', 'role', 'content', 'status'
        )
        messages = conversation.messages.filter(id__gt=after_id).values(*msg_fields)

    return JsonResponse({
        'messages': list(messages),
        'processing': list(processing),
        'activity': activity,
        'is_running': is_running,
        'running_project_ids': running_project_ids,
    })


@login_required
def sidebar_status(request):
    """사이드바 인디케이터 + 우측 패널 실시간 갱신용 경량 엔드포인트"""
    running_conv_ids = ClaudeProcessManager.get_running_conversation_ids(request.user.id)
    running_project_ids = list(
        Conversation.objects.filter(id__in=running_conv_ids).values_list('project_id', flat=True)
    ) if running_conv_ids else []

    result = {'running_project_ids': running_project_ids}

    # 프로젝트 ID가 지정되면 스토리보드/캡컷 탐지도 포함
    project_id = request.GET.get('project_id')
    if project_id:
        try:
            project = Project.objects.get(id=int(project_id), user=request.user)
            workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
            if workspace.exists():
                result['storyboards'] = _find_storyboards(workspace, project.id, project_slug=project.slug)
                result['capcut_projects'] = _find_capcut_projects(workspace, project.id, project_slug=project.slug)
            else:
                result['storyboards'] = []
                result['capcut_projects'] = []
        except (ValueError, Project.DoesNotExist):
            pass

    return JsonResponse(result)


@login_required
@require_POST
def stop_message(request, conversation_id):
    """Claude Code 프로세스 중단"""
    conversation = get_object_or_404(
        Conversation, id=conversation_id, project__user=request.user
    )
    stopped = ClaudeProcessManager.stop_process(request.user.id, conversation.id)

    if stopped:
        # processing 상태의 메시지를 stopped로 변경
        conversation.messages.filter(status='processing').update(status='stopped')

    return JsonResponse({'stopped': stopped})
