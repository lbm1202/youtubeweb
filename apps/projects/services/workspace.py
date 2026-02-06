import json
import os
import shutil
from pathlib import Path
from django.conf import settings


def init_workspace(user, project):
    """유저 워크스페이스 초기화: make-youtube 파일을 복사"""
    workspace = get_workspace_path(user)
    project_dir = workspace / 'project'

    # project 디렉토리에 파일이 이미 있으면 초기화 완료된 것
    if project_dir.exists() and any(project_dir.iterdir()):
        return

    workspace.mkdir(parents=True, exist_ok=True)
    project_dir.mkdir(parents=True, exist_ok=True)
    source = settings.MAKE_YOUTUBE_DIR

    # .claude/skills 복사 (프로젝트 레벨)
    skills_src = source / '.claude' / 'skills'
    skills_dst = project_dir / '.claude' / 'skills'
    if skills_src.exists():
        shutil.copytree(skills_src, skills_dst)

    # settings.json 동적 생성 (project 밖 → Claude가 수정 불가)
    _generate_settings_json(workspace, project_dir)

    # config.yaml 복사
    config_src = source / 'config.yaml'
    if config_src.exists():
        project_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(config_src, project_dir / 'config.yaml')

    # channels 복사
    channels_src = source / 'channels'
    if channels_src.exists():
        shutil.copytree(channels_src, project_dir / 'channels')

    # src 복사 (Python 스크립트)
    src_dir = source / 'src'
    if src_dir.exists():
        shutil.copytree(src_dir, project_dir / 'src')

    # .env.example → .env 복사
    env_src = source / '.env.example'
    if env_src.exists():
        shutil.copy2(env_src, project_dir / '.env')

    # CLAUDE.md 복사 (Claude Code가 읽을 수 있도록)
    claude_md = source / 'CLAUDE.md'
    if claude_md.exists():
        shutil.copy2(claude_md, project_dir / 'CLAUDE.md')

    # output 디렉토리 생성
    (project_dir / 'output').mkdir(exist_ok=True)
    (project_dir / 'input').mkdir(exist_ok=True)



def _generate_settings_json(workspace: Path, project_dir: Path):
    """Claude Code settings.json 생성

    보안 전략:
    - 상대경로 차단 (../**): CWD 밖 접근 차단
    - 홈 디렉토리 차단 (~/**): HOME 하위 파일 접근 차단
    - PreToolUse hook: 절대경로를 CWD 기준으로 검증하여 차단
    - 샌드박스: Bash 명령의 파일시스템 접근 제한
    """
    # PreToolUse hook용 검증 스크립트 생성
    hook_script = _create_path_guard_script(workspace, project_dir)

    settings_data = {
        "sandbox": {
            "enabled": False,
        },
        "permissions": {
            "deny": [
                # 상대경로 차단 (CWD 밖)
                "Read(../**)",
                "Write(../**)",
                "Edit(../**)",
                "Glob(../**)",
                "Grep(../**)",
                # 홈 디렉토리 차단
                "Read(~/**)",
                "Write(~/**)",
                "Edit(~/**)",
            ],
        },
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash|Read|Write|Edit|Glob|Grep",
                    "hooks": [
                        {
                            "type": "command",
                            "command": str(hook_script),
                        }
                    ],
                }
            ],
        },
    }

    ws_claude_dir = workspace / '.claude'
    ws_claude_dir.mkdir(parents=True, exist_ok=True)
    with open(ws_claude_dir / 'settings.json', 'w') as f:
        json.dump(settings_data, f, indent=2, ensure_ascii=False)


def _create_path_guard_script(workspace: Path, project_dir: Path) -> Path:
    """CWD 밖 절대경로 접근을 차단하는 PreToolUse hook 스크립트 생성

    허용 경로:
    - project_dir: 유저 작업 디렉토리 (CWD)
    """
    allowed_dirs = [str(project_dir.resolve())]
    allowed_dirs_json = json.dumps(allowed_dirs)

    # triple-quoted f-string으로 생성 (개별 라인 이스케이프 문제 회피)
    script = f'''#!/usr/bin/env python3
"""PreToolUse hook: CWD 밖 절대경로 접근 차단"""
import json
import sys
import os

ALLOWED_DIRS = {allowed_dirs_json}

def deny(reason):
    result = {{
        "hookSpecificOutput": {{
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}
    }}
    print(json.dumps(result))
    sys.exit(0)

def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_name = data.get("tool_name", "")
    tool_input = data.get("tool_input", {{}})

    # Bash 명령 검증
    if tool_name == "Bash":
        cmd = tool_input.get("command", "")
        cmd_lower = cmd.lower()
        # 위험 명령어 차단: 프로세스 kill/zombie, 서버 crash
        DANGEROUS = (
            "kill ", "kill\\t", "killall ", "pkill ", "pkill\\t",
            "killall\\t", "xkill",
            "shutdown", "reboot", "halt", "poweroff", "init ",
            ":()", "fork", "nohup ",
            "disown", "setsid",
            "ulimit", "cgroup",
            "signal", "SIGKILL", "SIGTERM", "SIGSTOP", "SIGHUP",
        )
        for d in DANGEROUS:
            if d in cmd or d in cmd_lower:
                deny(f"Access blocked: dangerous command detected ({{d.strip()}})")
        # kill 변형 차단 (os.kill, signal.signal 등)
        import re
        if re.search(r"os\\.kill|os\\.killpg|signal\\.signal|subprocess\\.Popen.*shell", cmd):
            deny("Access blocked: process manipulation via Python API")
        # .. 경로 참조 차단
        if ".." in cmd:
            deny("Access blocked: command references parent directory")
        # 절대경로 참조 차단 (ALLOWED_DIRS 및 시스템 경로는 허용)
        SYS = ("/usr", "/bin", "/sbin", "/opt", "/tmp", "/var/tmp", "/dev", "/Library")
        for token in cmd.split():
            t = token.strip('"' + "'" + "()=;|&><")
            if not t.startswith("/") or len(t) < 2:
                continue
            resolved = os.path.realpath(t)
            if resolved.startswith(SYS):
                continue
            ok = any(resolved == a or resolved.startswith(a + os.sep) for a in ALLOWED_DIRS)
            if not ok:
                deny("Access blocked: command references path outside working directory")
        sys.exit(0)

    # Glob/Grep pattern에 .. 포함 시 차단
    if tool_name == "Glob":
        pattern = tool_input.get("pattern", "")
        if ".." in pattern:
            deny("Access blocked: directory traversal in glob pattern")
    if tool_name == "Grep":
        grep_glob = tool_input.get("glob", "")
        if ".." in grep_glob:
            deny("Access blocked: directory traversal in grep glob")

    path = None
    if tool_name in ("Read", "Write", "Edit"):
        path = tool_input.get("file_path")
    elif tool_name in ("Glob", "Grep"):
        path = tool_input.get("path")

    if not path:
        sys.exit(0)

    cwd = data.get("cwd", "")
    if not os.path.isabs(path):
        path = os.path.join(cwd, path)
    resolved = os.path.realpath(path)

    for allowed in ALLOWED_DIRS:
        if resolved == allowed or resolved.startswith(allowed + os.sep):
            sys.exit(0)

    deny("Access blocked: path is outside the allowed working directory")

if __name__ == "__main__":
    main()
'''

    script_path = workspace / '.claude' / 'path_guard.py'
    script_path.parent.mkdir(parents=True, exist_ok=True)
    script_path.write_text(script)
    script_path.chmod(0o755)
    return script_path


def get_workspace_path(user):
    """유저 워크스페이스 경로 반환"""
    return settings.WORKSPACES_DIR / str(user.id)
