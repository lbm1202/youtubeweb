import fcntl
import json
import logging
import os
import pty
import select
import re
import shutil
import struct
import subprocess
import termios
import threading
import time
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages as django_messages
from django.http import JsonResponse
from django.conf import settings
from .forms import SignupForm, UserSettingsForm, ElevenLabsForm, WhiskCookiesForm, ElevenLabsVoiceForm, ElevenLabsModelForm

logger = logging.getLogger(__name__)


def signup(request):
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('projects:list')
    else:
        form = SignupForm()
    return render(request, 'accounts/signup.html', {'form': form})


# OAuth 상태: {user_id: {'url': str, 'master_fd': int, 'pid': int}}
_auth_state = {}


@login_required
def claude_auth(request):
    """Claude Code OAuth 연결 페이지 (관리자 전용)"""
    user = request.user

    if not user.is_superuser:
        django_messages.error(request, '관리자만 Claude Code를 설정할 수 있습니다.')
        return redirect('accounts:settings')

    from .models import User
    if User.is_claude_configured():
        return render(request, 'accounts/claude_auth.html', {
            'already_configured': True,
        })

    # 코드 제출 처리
    if request.method == 'POST':
        code = request.POST.get('code', '').strip()
        if code and user.id in _auth_state:
            _submit_auth_code(user.id, code)
            return render(request, 'accounts/claude_auth.html', {
                'code_submitted': True,
            })

    if request.GET.get('start') == '1':
        setup_dir = settings.CLAUDE_SETUP_DIR
        setup_dir.mkdir(parents=True, exist_ok=True)

        try:
            auth_url = _start_claude_auth(user, setup_dir)
            return render(request, 'accounts/claude_auth.html', {
                'auth_url': auth_url,
            })
        except Exception as e:
            return render(request, 'accounts/claude_auth.html', {
                'error': str(e),
            })

    # 이미 진행중이면
    state = _auth_state.get(user.id)
    if state and state.get('url'):
        return render(request, 'accounts/claude_auth.html', {
            'auth_url': state['url'],
        })

    return render(request, 'accounts/claude_auth.html')


@login_required
def claude_auth_check(request):
    """OAuth 인증 완료 확인 API (관리자 전용)"""
    user = request.user
    if not user.is_superuser:
        return JsonResponse({'authenticated': False})

    setup_dir = settings.CLAUDE_SETUP_DIR
    claude_dir = setup_dir / '.claude'

    authenticated = False

    # 인증 파일 확인: .claude.json (루트) 또는 .claude/ 디렉토리 내 파일
    claude_json = setup_dir / '.claude.json'
    if claude_json.exists():
        try:
            data = json.loads(claude_json.read_text())
            if 'oauthAccount' in data:
                authenticated = True
        except (json.JSONDecodeError, IOError):
            pass

    if not authenticated and claude_dir.exists():
        auth_files = list(claude_dir.glob('*.json')) + list(claude_dir.glob('auth*'))
        if auth_files:
            authenticated = True

    if authenticated:
        # Keychain에서 OAuth 토큰 추출 → 공유 경로에 저장
        _save_oauth_token()
        _cleanup_auth(user.id)

    return JsonResponse({'authenticated': authenticated})


def _start_claude_auth(user, workspace):
    """PTY로 claude setup-token 실행, TUI 출력에서 fallback URL 파싱"""
    # 이미 진행중이면 기존 URL
    state = _auth_state.get(user.id)
    if state and state.get('url'):
        return state['url']

    # 이전 프로세스 정리
    _cleanup_auth(user.id)

    claude_bin = shutil.which('claude')
    if not claude_bin:
        raise Exception('Claude Code CLI가 설치되어 있지 않습니다.')

    env = {
        **os.environ,
        'HOME': str(workspace),
        # 브라우저 자동 열기 방지
        'BROWSER': 'echo',
    }

    # PTY로 실행
    master_fd, slave_fd = pty.openpty()

    # 터미널 크기 설정 (Ink TUI 렌더링용)
    winsize = struct.pack('HHHH', 24, 80, 0, 0)
    fcntl.ioctl(slave_fd, termios.TIOCSWINSZ, winsize)

    pid = os.fork()
    if pid == 0:
        # 자식 프로세스
        os.close(master_fd)
        os.setsid()
        os.dup2(slave_fd, 0)
        os.dup2(slave_fd, 1)
        os.dup2(slave_fd, 2)
        if slave_fd > 2:
            os.close(slave_fd)
        os.chdir(str(workspace))
        os.execve(claude_bin, [claude_bin, 'setup-token'], env)
    else:
        os.close(slave_fd)

    _auth_state[user.id] = {
        'url': None,
        'master_fd': master_fd,
        'pid': pid,
        'drain_stop': False,
    }

    # TUI 출력에서 fallback URL 추출 (platform.claude.com 리다이렉트 URL)
    url = _read_fallback_url(master_fd, timeout=20)

    if url:
        _auth_state[user.id]['url'] = url
        # PTY 출력을 계속 읽어서 버퍼가 차지 않도록 백그라운드 스레드 시작
        _start_drain_thread(user.id)
        return url

    _cleanup_auth(user.id)
    raise Exception('OAuth URL을 가져올 수 없습니다. 다시 시도해주세요.')


def _read_fallback_url(master_fd, timeout=30):
    """PTY 출력에서 platform.claude.com 콜백 URL 추출

    Claude Code TUI는 80컬럼에서 URL을 줄바꿈하므로,
    줄바꿈을 제거하고 연결해서 파싱해야 함.
    URL 캡처 후 TUI가 입력 준비 완료될 때까지 추가 대기.
    """
    output = b''
    start_time = time.time()
    found_url = None

    while time.time() - start_time < timeout:
        try:
            r, _, _ = select.select([master_fd], [], [], 1.0)
            if r:
                data = os.read(master_fd, 4096)
                if data:
                    output += data
        except OSError:
            break

        # URL을 이미 찾았으면 TUI 입력 준비 완료 확인
        if found_url:
            # bracketed paste mode 활성화 = TUI 입력 준비 완료
            if b'\x1b[?2004h' in output:
                return found_url
            continue

        text = output.decode('utf-8', errors='ignore')
        # ANSI 이스케이프 제거
        clean = re.sub(r'\x1b\[[^a-zA-Z]*[a-zA-Z]|\x1b\[\?[^a-zA-Z]*[a-zA-Z]', '', text)

        # "Paste code here" 가 나오면 URL이 이미 출력된 것
        if 'Paste code' not in clean:
            continue

        # 줄바꿈 + 공백을 제거하여 URL 조각을 연결
        # 터미널 80컬럼 줄바꿈: \r\n + 선행 공백
        joined = re.sub(r'\r?\n\s*', '', clean)
        # 터미널 패딩 공백 제거
        joined = re.sub(r'\s{2,}', ' ', joined)

        match = re.search(
            r'(https://claude\.ai/oauth/authorize\?[^\s]+)',
            joined
        )
        if match:
            url = match.group(1)
            url = url.rstrip('.')
            found_url = url
            # TUI 준비 완료 대기 계속

    return found_url


def _start_drain_thread(user_id):
    """PTY 출력을 계속 읽어서 버퍼 블로킹 방지"""
    state = _auth_state.get(user_id)
    if not state:
        return

    def drain():
        master_fd = state.get('master_fd')
        while not state.get('drain_stop'):
            try:
                r, _, _ = select.select([master_fd], [], [], 1.0)
                if r:
                    data = os.read(master_fd, 4096)
                    if not data:
                        break
            except OSError:
                break

    t = threading.Thread(target=drain, daemon=True)
    t.start()


def _submit_auth_code(user_id, code):
    """인증 코드를 Claude Code PTY에 전달

    Ink TUI는 raw mode이므로 Enter = \\r (carriage return).
    문자를 개별 전송하여 TUI 입력 필드에 입력.
    """
    state = _auth_state.get(user_id)
    if not state or 'master_fd' not in state:
        return
    try:
        master_fd = state['master_fd']
        # 문자를 개별 전송 (Ink raw mode 대응)
        for ch in code:
            os.write(master_fd, ch.encode())
            time.sleep(0.01)
        # Enter = carriage return (PTY raw mode)
        time.sleep(0.05)
        os.write(master_fd, b'\r')
    except OSError:
        pass


def _save_oauth_token():
    """macOS Keychain에서 Claude Code OAuth 토큰을 추출하여 DB에 저장"""
    from .models import SiteConfig
    try:
        result = subprocess.run(
            ['security', 'find-generic-password',
             '-s', 'Claude Code-credentials', '-w'],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0 or not result.stdout.strip():
            logger.warning("Keychain에서 Claude Code 토큰을 찾을 수 없습니다")
            return

        cred_data = json.loads(result.stdout.strip())
        oauth = cred_data.get('claudeAiOauth', {})
        access_token = oauth.get('accessToken')
        if not access_token:
            logger.warning("Keychain 데이터에 accessToken이 없습니다")
            return

        config = SiteConfig.load()
        config.claude_oauth_token = json.dumps(cred_data)
        config.save(update_fields=['claude_oauth_token'])
        logger.info("공유 OAuth 토큰 DB 저장 완료")
    except Exception as e:
        logger.exception(f"OAuth 토큰 저장 실패: {e}")


def get_oauth_token():
    """DB에서 공유 OAuth access token을 읽어 반환 (만료 시 자동 갱신)"""
    from .models import SiteConfig
    try:
        config = SiteConfig.load()
        if not config.claude_oauth_token:
            return None
        data = json.loads(config.claude_oauth_token)
        oauth = data.get('claudeAiOauth', {})
        access_token = oauth.get('accessToken')
        if not access_token:
            return None

        # 만료 확인 (10분 여유)
        expires_at = oauth.get('expiresAt', 0)
        if time.time() * 1000 < expires_at - 600_000:
            return access_token

        # 만료됨 → refresh token으로 갱신
        refresh_token = oauth.get('refreshToken')
        if not refresh_token:
            return access_token  # refresh 불가, 기존 토큰 반환

        new_token = _refresh_oauth_token(config, data, oauth)
        return new_token or access_token
    except (json.JSONDecodeError, Exception):
        return None


def _refresh_oauth_token(config, data, oauth):
    """OAuth access token을 refresh token으로 갱신"""
    import requests as http_requests
    try:
        response = http_requests.post(
            'https://platform.claude.com/v1/oauth/token',
            json={
                'grant_type': 'refresh_token',
                'refresh_token': oauth['refreshToken'],
                'client_id': '9d1c250a-e61b-44d9-88ed-5944d1962f5e',
                'scope': ' '.join(oauth.get('scopes', [
                    'user:profile', 'user:inference',
                    'user:sessions:claude_code', 'user:mcp_servers',
                ])),
            },
            headers={
                'Content-Type': 'application/json',
                'User-Agent': 'claude-code/2.1.27',
            },
            timeout=15,
        )
        if response.status_code != 200:
            logger.warning(f"OAuth 토큰 갱신 실패: {response.status_code}")
            return None

        result = response.json()
        new_access = result['access_token']
        new_refresh = result.get('refresh_token', oauth['refreshToken'])
        new_expires_at = int(time.time() * 1000) + result['expires_in'] * 1000

        data['claudeAiOauth']['accessToken'] = new_access
        data['claudeAiOauth']['refreshToken'] = new_refresh
        data['claudeAiOauth']['expiresAt'] = new_expires_at

        config.claude_oauth_token = json.dumps(data)
        config.save(update_fields=['claude_oauth_token'])
        logger.info("OAuth 토큰 자동 갱신 완료")
        return new_access
    except Exception as e:
        logger.warning(f"OAuth 토큰 갱신 중 오류: {e}")
        return None


@login_required
def user_settings(request):
    """사용자 설정 페이지"""
    if request.method == 'POST':
        form = UserSettingsForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            django_messages.success(request, '설정이 저장되었습니다.')
            return redirect('accounts:settings')
    else:
        form = UserSettingsForm(instance=request.user)

    return render(request, 'accounts/settings.html', {'form': form})


@login_required
def admin_api_keys(request):
    """관리자 API 키 관리 페이지"""
    if not request.user.is_superuser:
        django_messages.error(request, '관리자만 접근할 수 있습니다.')
        return redirect('accounts:settings')

    from .models import SiteConfig, ElevenLabsVoice, ElevenLabsModel

    el_form = None
    whisk_form = None

    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'elevenlabs':
            el_form = ElevenLabsForm(request.POST, instance=SiteConfig.load())
            if el_form.is_valid():
                el_form.save()
                django_messages.success(request, 'ElevenLabs API 키가 저장되었습니다.')
                return redirect('accounts:admin_api_keys')
        elif action == 'whisk_cookies':
            whisk_form = WhiskCookiesForm(request.POST, instance=SiteConfig.load())
            if whisk_form.is_valid():
                whisk_form.save()
                django_messages.success(request, 'Whisk 쿠키가 저장되었습니다.')
                return redirect('accounts:admin_api_keys')

    if el_form is None:
        el_form = ElevenLabsForm(instance=SiteConfig.load())
    if whisk_form is None:
        whisk_form = WhiskCookiesForm(instance=SiteConfig.load())

    return render(request, 'accounts/admin_api_keys.html', {
        'el_form': el_form,
        'whisk_form': whisk_form,
        'voices': ElevenLabsVoice.objects.all(),
        'models': ElevenLabsModel.objects.all(),
        'voice_form': ElevenLabsVoiceForm(),
        'model_form': ElevenLabsModelForm(),
    })


@login_required
@require_POST
def voice_add(request):
    """보이스 추가 (관리자 전용)"""
    if not request.user.is_superuser:
        django_messages.error(request, '관리자만 보이스를 추가할 수 있습니다.')
        return redirect('accounts:settings')
    form = ElevenLabsVoiceForm(request.POST)
    if form.is_valid():
        form.save()
        django_messages.success(request, '보이스가 추가되었습니다.')
    else:
        for err in form.errors.values():
            django_messages.error(request, err[0])
    return redirect('accounts:settings')


@login_required
@require_POST
def voice_delete(request, pk):
    """보이스 삭제 (관리자 전용)"""
    if not request.user.is_superuser:
        django_messages.error(request, '관리자만 보이스를 삭제할 수 있습니다.')
        return redirect('accounts:settings')
    from .models import ElevenLabsVoice
    voice = get_object_or_404(ElevenLabsVoice, pk=pk)
    voice.delete()
    django_messages.success(request, '보이스가 삭제되었습니다.')
    return redirect('accounts:settings')


@login_required
@require_POST
def model_add(request):
    """모델 추가 (관리자 전용)"""
    if not request.user.is_superuser:
        django_messages.error(request, '관리자만 모델을 추가할 수 있습니다.')
        return redirect('accounts:settings')
    form = ElevenLabsModelForm(request.POST)
    if form.is_valid():
        form.save()
        django_messages.success(request, '모델이 추가되었습니다.')
    else:
        for err in form.errors.values():
            django_messages.error(request, err[0])
    return redirect('accounts:settings')


@login_required
@require_POST
def model_delete(request, pk):
    """모델 삭제 (관리자 전용)"""
    if not request.user.is_superuser:
        django_messages.error(request, '관리자만 모델을 삭제할 수 있습니다.')
        return redirect('accounts:settings')
    from .models import ElevenLabsModel
    model = get_object_or_404(ElevenLabsModel, pk=pk)
    model.delete()
    django_messages.success(request, '모델이 삭제되었습니다.')
    return redirect('accounts:settings')


@login_required
@require_POST
def disconnect_claude(request):
    """Claude Code 연동 해제 (관리자 전용)"""
    user = request.user
    if not user.is_superuser:
        django_messages.error(request, '관리자만 Claude Code 연동을 해제할 수 있습니다.')
        return redirect('accounts:settings')

    # DB에서 토큰 삭제
    from .models import SiteConfig
    config = SiteConfig.load()
    config.claude_oauth_token = ''
    config.save(update_fields=['claude_oauth_token'])

    # setup 디렉토리 정리
    setup_dir = settings.CLAUDE_SETUP_DIR
    if setup_dir.exists():
        shutil.rmtree(setup_dir, ignore_errors=True)

    django_messages.success(request, 'Claude Code 연동이 해제되었습니다.')
    return redirect('accounts:settings')


@login_required
@require_POST
def reset_workspace(request):
    """Workspace 초기화 (비밀번호 필요, 모든 프로젝트 삭제)"""
    user = request.user
    password = request.POST.get('password', '')

    if not user.check_password(password):
        django_messages.error(request, '비밀번호가 올바르지 않습니다.')
        return redirect('accounts:settings')

    # 모든 프로젝트 삭제 (CASCADE → conversation, message 삭제)
    user.project_set.all().delete()

    # Workspace 디렉토리 삭제
    workspace = settings.WORKSPACES_DIR / str(user.id)
    if workspace.exists():
        shutil.rmtree(workspace, ignore_errors=True)

    # HOME 디렉토리 삭제 (.homes/{user_id}/)
    home_dir = settings.CLAUDE_HOMES_DIR / str(user.id)
    if home_dir.exists():
        shutil.rmtree(home_dir, ignore_errors=True)

    django_messages.success(request, 'Workspace가 초기화되었습니다. 모든 프로젝트가 삭제되었습니다.')
    return redirect('accounts:settings')


def _cleanup_auth(user_id):
    """인증 프로세스 정리"""
    state = _auth_state.pop(user_id, None)
    if not state:
        return
    state['drain_stop'] = True
    try:
        if 'master_fd' in state:
            os.close(state['master_fd'])
    except OSError:
        pass
    try:
        if 'pid' in state:
            os.kill(state['pid'], 9)
            os.waitpid(state['pid'], os.WNOHANG)
    except (OSError, ChildProcessError):
        pass
