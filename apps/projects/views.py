import json
import mimetypes
import shutil

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.utils.text import slugify
from django.http import FileResponse, Http404, JsonResponse
from pathlib import Path
from django.conf import settings
from django.urls import reverse
from .models import Project
from .forms import ProjectCreateForm
from .services.workspace import init_workspace


@login_required
def project_list(request):
    projects = Project.objects.filter(user=request.user)
    return render(request, 'projects/list.html', {'projects': projects})


@login_required
def project_create(request):
    if request.method == 'POST':
        form = ProjectCreateForm(request.POST, user=request.user)
        if form.is_valid():
            project = form.save(commit=False)
            project.user = request.user
            project.slug = slugify(project.title, allow_unicode=True)
            project.save()
            init_workspace(request.user, project)
            return redirect('chat:room', project_id=project.id)
    else:
        form = ProjectCreateForm(user=request.user)
    return render(request, 'projects/create.html', {'form': form})


@login_required
@require_POST
def project_delete(request, project_id):
    """프로젝트 삭제 (CASCADE로 Conversation, Message도 삭제 + 워크스페이스 파일 삭제)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project'
    for section in ('output', 'input'):
        section_dir = workspace / section
        if not section_dir.exists():
            continue
        for channel_dir in section_dir.iterdir():
            if not channel_dir.is_dir():
                continue
            project_dir = channel_dir / project.slug
            if project_dir.exists() and project_dir.is_dir():
                shutil.rmtree(project_dir)
    project.delete()
    return redirect('projects:list')


@login_required
def project_detail(request, project_id):
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
    files = []
    storyboards = []
    if workspace.exists():
        files = _list_project_files(workspace, project.slug)
        storyboards = _find_storyboards(workspace, project_id, project_slug=project.slug)
    return render(request, 'projects/detail.html', {
        'project': project,
        'files': files,
        'storyboards': storyboards,
    })


@login_required
def file_browser(request, project_id):
    """파일 브라우저 페이지 (새 탭)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    return render(request, 'projects/file_browser.html', {'project': project})


@login_required
def file_download(request, project_id, file_path):
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project'
    full_path = (workspace / file_path).resolve()
    # Path traversal 방지
    if not str(full_path).startswith(str(workspace.resolve())):
        raise Http404
    if not full_path.exists() or not full_path.is_file():
        raise Http404
    return FileResponse(open(full_path, 'rb'), as_attachment=True)


@login_required
def file_view(request, project_id, file_path):
    """파일을 인라인으로 표시 (이미지 등)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project'
    full_path = (workspace / file_path).resolve()
    if not str(full_path).startswith(str(workspace.resolve())):
        raise Http404
    if not full_path.exists() or not full_path.is_file():
        raise Http404
    content_type, _ = mimetypes.guess_type(str(full_path))
    return FileResponse(open(full_path, 'rb'), content_type=content_type or 'application/octet-stream')


@login_required
def project_storyboard(request, project_id, output_path):
    """스토리보드 뷰어 페이지"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
    output_dir = (workspace / output_path).resolve()
    if not str(output_dir).startswith(str(workspace.resolve())):
        raise Http404
    storyboard_path = output_dir / '_intermediate' / 'storyboard.json'
    if not storyboard_path.exists():
        raise Http404
    with open(storyboard_path, 'r', encoding='utf-8') as f:
        storyboard_data = json.load(f)
    # 이미지 URL을 Django file_view URL로 변환
    _convert_image_urls(storyboard_data, project_id, output_path)
    api_url = reverse('projects:storyboard_api', args=[project_id, output_path])
    return render(request, 'projects/storyboard.html', {
        'project': project,
        'output_path': output_path,
        'storyboard_json': json.dumps(storyboard_data, ensure_ascii=False),
        'api_url': api_url,
    })


@login_required
def storyboard_api(request, project_id, output_path):
    """스토리보드 JSON API (자동 새로고침용)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
    output_dir = (workspace / output_path).resolve()
    if not str(output_dir).startswith(str(workspace.resolve())):
        raise Http404
    storyboard_path = output_dir / '_intermediate' / 'storyboard.json'
    if not storyboard_path.exists():
        raise Http404
    with open(storyboard_path, 'r', encoding='utf-8') as f:
        storyboard_data = json.load(f)
    _convert_image_urls(storyboard_data, project_id, output_path)
    return JsonResponse(storyboard_data)


@login_required
def capcut_download(request, project_id, output_path):
    """CapCut 프로젝트 ZIP 다운로드"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project' / 'output'
    output_dir = (workspace / output_path).resolve()
    if not str(output_dir).startswith(str(workspace.resolve())):
        raise Http404
    zip_path = output_dir / 'capcut_project.zip'
    if not zip_path.exists():
        raise Http404
    filename = f'{output_dir.name}_capcut.zip'
    return FileResponse(open(zip_path, 'rb'), as_attachment=True, filename=filename)


@login_required
def file_tree_api(request, project_id):
    """파일 트리 JSON API (output + input)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project'

    result = {}
    for section in ('output', 'input'):
        section_dir = workspace / section
        result[section] = _list_project_files(section_dir, project.slug, prefix=section) if section_dir.exists() else []

    return JsonResponse(result)


@login_required
def file_content_view(request, project_id, file_path):
    """텍스트 파일 내용을 HTML 페이지로 렌더링 (새 탭용)"""
    project = get_object_or_404(Project, id=project_id, user=request.user)
    workspace = settings.WORKSPACES_DIR / str(request.user.id) / 'project'
    full_path = (workspace / file_path).resolve()
    if not str(full_path).startswith(str(workspace.resolve())):
        raise Http404
    if not full_path.exists() or not full_path.is_file():
        raise Http404

    suffix = full_path.suffix.lower()
    if suffix not in ('.md', '.txt', '.json', '.yaml', '.yml', '.srt'):
        raise Http404

    content = full_path.read_text(encoding='utf-8')
    file_type = 'markdown' if suffix == '.md' else 'code'

    return render(request, 'projects/file_content.html', {
        'project': project,
        'file_name': full_path.name,
        'file_path': file_path,
        'content': content,
        'file_type': file_type,
    })


def _convert_image_urls(storyboard_data, project_id, output_path):
    """storyboard.json의 image_path를 Django file_view URL로 변환"""
    for scene in storyboard_data.get('scenes', []):
        image_path = scene.get('image_path')
        if image_path:
            # image_path는 보통 "../images/scene_001.png" 또는 "images/scene_001.png"
            clean_path = image_path.lstrip('./')
            if clean_path.startswith('../'):
                clean_path = clean_path[3:]
            file_path = f'output/{output_path}/{clean_path}'
            scene['image_url'] = reverse('projects:file_view', args=[project_id, file_path])


def _find_storyboards(output_dir, project_id, project_slug=None):
    """output 디렉토리에서 storyboard.json이 있는 영상 폴더를 탐지
    구조: output/{channel}/{project_slug}/{video_title}/_intermediate/storyboard.json
    project_slug이 지정되면 해당 프로젝트 디렉토리만 검색"""
    storyboards = []
    if not output_dir.exists():
        return storyboards
    for channel_dir in sorted(output_dir.iterdir()):
        if not channel_dir.is_dir():
            continue
        # project_slug이 지정되면 해당 디렉토리만, 아니면 모든 하위 디렉토리
        if project_slug:
            project_dirs = [channel_dir / project_slug]
        else:
            project_dirs = [d for d in sorted(channel_dir.iterdir()) if d.is_dir()]
        for project_dir in project_dirs:
            if not project_dir.exists() or not project_dir.is_dir():
                continue
            for video_dir in sorted(project_dir.iterdir()):
                if not video_dir.is_dir():
                    continue
                storyboard_path = video_dir / '_intermediate' / 'storyboard.json'
                if storyboard_path.exists():
                    output_path = f'{channel_dir.name}/{project_dir.name}/{video_dir.name}'
                    storyboards.append({
                        'channel': channel_dir.name,
                        'title': video_dir.name,
                        'output_path': output_path,
                        'url': reverse('projects:storyboard', args=[project_id, output_path]),
                    })
    return storyboards


def _find_capcut_projects(output_dir, project_id, project_slug=None):
    """output 디렉토리에서 capcut_project.zip이 있는 영상 폴더를 탐지
    구조: output/{channel}/{project_slug}/{video_title}/capcut_project.zip"""
    capcuts = []
    if not output_dir.exists():
        return capcuts
    for channel_dir in sorted(output_dir.iterdir()):
        if not channel_dir.is_dir():
            continue
        if project_slug:
            project_dirs = [channel_dir / project_slug]
        else:
            project_dirs = [d for d in sorted(channel_dir.iterdir()) if d.is_dir()]
        for project_dir in project_dirs:
            if not project_dir.exists() or not project_dir.is_dir():
                continue
            for video_dir in sorted(project_dir.iterdir()):
                if not video_dir.is_dir():
                    continue
                zip_path = video_dir / 'capcut_project.zip'
                if zip_path.exists():
                    output_path = f'{channel_dir.name}/{project_dir.name}/{video_dir.name}'
                    capcuts.append({
                        'title': video_dir.name,
                        'url': reverse('projects:capcut_download', args=[project_id, output_path]),
                    })
    return capcuts


def _list_project_files(section_dir, project_slug, prefix='output'):
    """프로젝트 slug에 해당하는 파일만 반환 ({prefix}/{channel}/{project_slug}/...)"""
    items = []
    if not section_dir.exists():
        return items
    for channel_dir in sorted(section_dir.iterdir()):
        if not channel_dir.is_dir():
            continue
        project_dir = channel_dir / project_slug
        if not project_dir.exists() or not project_dir.is_dir():
            continue
        children = _list_files(project_dir, section_dir, prefix)
        items.append({
            'name': channel_dir.name,
            'path': f'{prefix}/{channel_dir.name}',
            'is_dir': True,
            'children': [{
                'name': project_slug,
                'path': f'{prefix}/{channel_dir.name}/{project_slug}',
                'is_dir': True,
                'children': children,
            }],
        })
    return items


def _list_files(directory, base_path, prefix='output'):
    """디렉토리의 파일 목록을 재귀적으로 반환"""
    items = []
    for item in sorted(directory.iterdir()):
        rel_path = f'{prefix}/{item.relative_to(base_path)}'
        if item.is_dir():
            items.append({
                'name': item.name,
                'path': rel_path,
                'is_dir': True,
                'children': _list_files(item, base_path, prefix),
            })
        else:
            items.append({
                'name': item.name,
                'path': rel_path,
                'is_dir': False,
                'size': item.stat().st_size,
            })
    return items
