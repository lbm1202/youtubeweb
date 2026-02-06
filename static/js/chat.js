/**
 * 채팅 UI - 메시지 전송 + 폴링 + 끼워넣기
 */
(function() {
    // Markdown 렌더링 설정
    marked.use({ breaks: true, gfm: true });

    const messagesEl = document.getElementById('chat-messages');
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');

    let lastMessageId = 0;
    let isProcessing = false;
    let pollInterval = null;

    // 초기 lastMessageId 설정
    const existingMessages = messagesEl.querySelectorAll('.chat-message');
    if (existingMessages.length > 0) {
        lastMessageId = parseInt(existingMessages[existingMessages.length - 1].dataset.id) || 0;
    }

    // Textarea 자동 높이 조절
    function autoResize() {
        input.style.height = 'auto';
        input.style.height = Math.min(input.scrollHeight, 150) + 'px';
    }
    input.addEventListener('input', autoResize);

    // 메시지 전송 (처리중이어도 전송 가능 → 서버가 기존 프로세스 중단 후 새로 시작)
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const content = input.value.trim();
        if (!content) return;

        input.value = '';
        input.style.height = 'auto';

        // 빈 상태 메시지 제거
        const emptyEl = document.getElementById('chat-empty');
        if (emptyEl) emptyEl.remove();

        // 유저 메시지 즉시 표시
        const userEl = appendMessage('user', content);

        // 서버에 전송
        sendToServer(content, userEl);
    });

    // 서버에 메시지 전송
    async function sendToServer(content, userEl) {
        // 폴링 일시 중지 (중복 방지)
        stopPolling();
        isProcessing = true;
        updateInputArea(true);

        try {
            const res = await fetch(`/chat/${CONVERSATION_ID}/send/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': CSRF_TOKEN,
                },
                body: `content=${encodeURIComponent(content)}`,
            });

            const data = await res.json();

            if (data.error) {
                // 동시 채팅 제한 등 서버 에러 → 유저 메시지 제거 후 알림
                if (userEl) userEl.remove();
                showChatError(data.error);
                isProcessing = false;
                updateInputArea(false);
                return;
            }

            // 중단된 메시지 UI 업데이트
            if (data.stopped_messages) {
                for (const msg of data.stopped_messages) {
                    markMessageStopped(msg.id);
                }
            }

            if (data.assistant_message) {
                if (data.user_message && userEl) {
                    userEl.dataset.id = data.user_message.id;
                    lastMessageId = data.user_message.id;
                }
                appendMessage('assistant processing', '', data.assistant_message.id);
                setSidebarRunning(true);
                startPolling();
            }
        } catch (err) {
            appendMessage('assistant', '오류가 발생했습니다.');
            isProcessing = false;
            updateInputArea(false);
        }
    }

    // 메시지를 중단됨 상태로 UI 업데이트
    function markMessageStopped(msgId) {
        const el = messagesEl.querySelector(`[data-id="${msgId}"]`);
        if (!el) return;
        el.classList.remove('processing');
        el.classList.add('stopped');
        const activityEl = el.querySelector('.msg-activity');
        if (activityEl) activityEl.remove();
        if (!el.querySelector('.msg-status-badge')) {
            const badge = document.createElement('div');
            badge.className = 'msg-status-badge stopped';
            badge.textContent = '중단됨';
            el.appendChild(badge);
        }
    }

    // Enter로 전송 (Shift+Enter는 줄바꿈, 한글 조합중이면 무시)
    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
            e.preventDefault();
            form.dispatchEvent(new Event('submit'));
        }
    });

    // 폴링 시작
    function startPolling() {
        if (pollInterval) return;
        pollInterval = setInterval(pollMessages, 3000);
    }

    // 폴링 중지
    function stopPolling() {
        if (pollInterval) {
            clearInterval(pollInterval);
            pollInterval = null;
        }
    }

    // 메시지 폴링
    async function pollMessages() {
        try {
            const res = await fetch(`/chat/${CONVERSATION_ID}/poll/?after=${lastMessageId}`);
            const data = await res.json();

            // 새 메시지 처리
            for (const msg of data.messages) {
                const existing = messagesEl.querySelector(`[data-id="${msg.id}"]`);
                if (existing) {
                    // 기존 메시지 업데이트
                    const contentEl = existing.querySelector('.msg-content');
                    if (contentEl) {
                        contentEl.innerHTML = formatContent(msg.content);
                    }
                    const wasProcessing = existing.classList.contains('processing');
                    // 상태 클래스 업데이트
                    let statusClass = '';
                    if (msg.status === 'processing') statusClass = 'processing';
                    else if (msg.status === 'stopped') statusClass = 'stopped';
                    existing.className = `chat-message ${msg.role} ${statusClass}`.trim();
                    // processing → 완료/중단 시 활동 표시 제거
                    if (wasProcessing && msg.status !== 'processing') {
                        const activityEl = existing.querySelector('.msg-activity');
                        if (activityEl) activityEl.remove();
                    }
                    // 중단 뱃지 추가
                    if (msg.status === 'stopped' && !existing.querySelector('.msg-status-badge')) {
                        const badge = document.createElement('div');
                        badge.className = 'msg-status-badge stopped';
                        badge.textContent = '중단됨';
                        existing.appendChild(badge);
                    }
                    // 소요시간 표시
                    if (msg.duration_ms && msg.role === 'assistant') {
                        updateDurationBadge(existing, msg.duration_ms);
                    }
                } else {
                    const newEl = appendMessage(msg.role, msg.content, msg.id);
                    if (msg.duration_ms && msg.role === 'assistant') {
                        updateDurationBadge(newEl, msg.duration_ms);
                    }
                }
                // processing 메시지는 lastMessageId를 넘기지 않음
                // → 완료될 때까지 계속 폴링에 포함되도록
                if (msg.id > lastMessageId && msg.status !== 'processing') {
                    lastMessageId = msg.id;
                }
            }

            // processing 상태 업데이트
            for (const msg of data.processing) {
                const existing = messagesEl.querySelector(`[data-id="${msg.id}"]`);
                if (existing && msg.content) {
                    const contentEl = existing.querySelector('.msg-content');
                    if (contentEl) {
                        contentEl.innerHTML = formatContent(msg.content);
                    }
                }
            }

            // 활동 상태 업데이트
            updateActivity(data.activity);

            // 사이드바 인디케이터 전체 갱신
            if (data.running_project_ids) {
                updateSidebarIndicators(data.running_project_ids);
            }

            // 처리 완료 확인 (is_running + processing 둘 다 확인하여 race condition 방지)
            const hasProcessing = data.processing.length > 0;
            const serverRunning = data.is_running;
            if (!hasProcessing && !serverRunning && isProcessing) {
                // 즉시 상태 전환 (재진입 방지)
                isProcessing = false;
                updateInputArea(false);
                setSidebarRunning(false);
                stopPolling();
                // 1초 후 최종 폴링 1회: _execute 스레드의 마지막 .save() 반영 확보
                setTimeout(finalPoll, 1000);
            }
        } catch (err) {
            console.error('Poll error:', err);
        }
    }

    // 메시지 DOM 추가 (요소 반환)
    function appendMessage(className, content, id) {
        const div = document.createElement('div');
        div.className = `chat-message ${className}`;
        if (id) div.dataset.id = id;

        const contentDiv = document.createElement('div');
        contentDiv.className = 'msg-content';
        contentDiv.innerHTML = formatContent(content);
        div.appendChild(contentDiv);

        // processing 메시지에 활동 상태 표시 영역 추가 (안보기 모드에서는 생략)
        if (className.includes('processing') && ACTIVITY_DISPLAY !== 'hidden') {
            const activityDiv = document.createElement('div');
            activityDiv.className = 'msg-activity';
            activityDiv.textContent = ACTIVITY_DISPLAY === 'detailed' ? '[시스템] 세션 초기화중...' : '초기화중...';
            div.appendChild(activityDiv);
        }

        messagesEl.appendChild(div);
        scrollToBottom();
        return div;
    }

    function showChatError(message) {
        const div = document.createElement('div');
        div.className = 'chat-error-toast';
        div.textContent = message;
        messagesEl.appendChild(div);
        scrollToBottom();
        setTimeout(() => div.remove(), 5000);
    }

    function scrollToBottom() {
        requestAnimationFrame(() => {
            messagesEl.scrollTop = messagesEl.scrollHeight;
        });
    }

    // 활동 상태 업데이트
    function updateActivity(activity) {
        const processingMsgs = messagesEl.querySelectorAll('.chat-message.processing');
        processingMsgs.forEach(msg => {
            let activityEl = msg.querySelector('.msg-activity');
            if (activity) {
                if (!activityEl) {
                    activityEl = document.createElement('div');
                    activityEl.className = 'msg-activity';
                    msg.appendChild(activityEl);
                }
                activityEl.textContent = activity;
                activityEl.style.display = '';
            } else if (activityEl) {
                activityEl.style.display = 'none';
            }
        });
    }

    // 입력 영역 상태 전환
    function updateInputArea(processing) {
        stopBtn.style.display = processing ? '' : 'none';
        // 전송 버튼은 항상 활성화 (처리중이어도 새 메시지 끼워넣기 가능)
        sendBtn.disabled = false;
        sendBtn.style.display = '';
    }

    // 중단 버튼 생성
    const stopBtn = document.createElement('button');
    stopBtn.type = 'button';
    stopBtn.className = 'chat-stop-btn';
    stopBtn.textContent = '중단';
    stopBtn.style.display = 'none';
    sendBtn.parentNode.insertBefore(stopBtn, sendBtn.nextSibling);

    // 중단 버튼 클릭
    stopBtn.addEventListener('click', async () => {
        stopBtn.disabled = true;
        try {
            await fetch(`/chat/${CONVERSATION_ID}/stop/`, {
                method: 'POST',
                headers: { 'X-CSRFToken': CSRF_TOKEN },
            });
        } catch (err) {
            console.error('Stop error:', err);
        }
        stopBtn.disabled = false;
    });

    // 최종 폴링: 완료 후 마지막 content 확보용 (상태 전환 없음)
    async function finalPoll() {
        try {
            const res = await fetch(`/chat/${CONVERSATION_ID}/poll/?after=0`);
            const data = await res.json();
            // 모든 메시지의 최신 content 반영
            for (const msg of data.messages) {
                const existing = messagesEl.querySelector(`[data-id="${msg.id}"]`);
                if (existing) {
                    const contentEl = existing.querySelector('.msg-content');
                    if (contentEl) {
                        contentEl.innerHTML = formatContent(msg.content);
                    }
                    let statusClass = '';
                    if (msg.status === 'stopped') statusClass = 'stopped';
                    else if (msg.status === 'processing') statusClass = 'processing';
                    existing.className = `chat-message ${msg.role} ${statusClass}`.trim();
                    // 활동 표시 제거 (완료된 메시지)
                    if (msg.status !== 'processing') {
                        const activityEl = existing.querySelector('.msg-activity');
                        if (activityEl) activityEl.remove();
                    }
                    // 중단 뱃지 추가
                    if (msg.status === 'stopped' && !existing.querySelector('.msg-status-badge')) {
                        const badge = document.createElement('div');
                        badge.className = 'msg-status-badge stopped';
                        badge.textContent = '중단됨';
                        existing.appendChild(badge);
                    }
                    // 소요시간 표시
                    if (msg.duration_ms && msg.role === 'assistant') {
                        updateDurationBadge(existing, msg.duration_ms);
                    }
                }
                if (msg.id > lastMessageId) {
                    lastMessageId = msg.id;
                }
            }
        } catch (err) {
            console.error('Final poll error:', err);
        }
    }

    // 소요시간 포맷팅 (ms → "1분 6초" 또는 "3.2초")
    function formatDuration(ms) {
        if (!ms) return null;
        const totalSec = ms / 1000;
        if (totalSec < 60) {
            return totalSec.toFixed(1) + '초';
        }
        const min = Math.floor(totalSec / 60);
        const sec = Math.round(totalSec % 60);
        return min + '분 ' + sec + '초';
    }

    // 소요시간 뱃지 추가/업데이트
    function updateDurationBadge(el, durationMs) {
        if (!durationMs) return;
        let badge = el.querySelector('.msg-duration');
        if (!badge) {
            badge = document.createElement('div');
            badge.className = 'msg-duration';
            el.appendChild(badge);
        }
        badge.textContent = formatDuration(durationMs);
    }

    // Markdown 렌더링
    function formatContent(text) {
        if (!text) return '<span style="color:var(--text-muted);">응답 대기중...</span>';
        const html = marked.parse(text);
        return DOMPurify.sanitize(html);
    }

    // 서버 렌더링된 메시지에 마크다운 적용
    document.querySelectorAll('.msg-content').forEach(el => {
        const raw = el.textContent;
        if (raw && raw.trim()) {
            el.innerHTML = formatContent(raw);
        }
    });

    // 초기 렌더링된 메시지의 소요시간 포맷팅
    document.querySelectorAll('.msg-duration[data-ms]').forEach(el => {
        const ms = parseInt(el.dataset.ms);
        if (ms) el.textContent = formatDuration(ms);
    });

    // 사이드바 실행중 인디케이터 토글 (현재 프로젝트)
    function setSidebarRunning(running) {
        const wrap = document.querySelector(`.sidebar-item-wrap[data-project-id="${PROJECT_ID}"]`);
        if (!wrap) return;
        const link = wrap.querySelector('.sidebar-item-link');
        if (!link) return;
        const existing = link.querySelector('.sidebar-running-dot');
        if (running && !existing) {
            const dot = document.createElement('span');
            dot.className = 'sidebar-running-dot';
            link.prepend(dot);
        } else if (!running && existing) {
            existing.remove();
        }
    }

    // 사이드바 실행중 인디케이터 전체 갱신 (모든 프로젝트)
    function updateSidebarIndicators(runningIds) {
        document.querySelectorAll('.sidebar-item-wrap').forEach(wrap => {
            const pid = parseInt(wrap.dataset.projectId);
            const link = wrap.querySelector('.sidebar-item-link');
            if (!link) return;
            const dot = link.querySelector('.sidebar-running-dot');
            const isRunning = runningIds.includes(pid);
            if (isRunning && !dot) {
                const newDot = document.createElement('span');
                newDot.className = 'sidebar-running-dot';
                link.prepend(newDot);
            } else if (!isRunning && dot) {
                dot.remove();
            }
        });
    }

    // 사이드바 인디케이터 전용 폴링 (항상 동작, 10초 간격)
    let sidebarPollInterval = null;

    async function pollSidebarStatus() {
        try {
            const res = await fetch(`/chat/sidebar-status/?project_id=${PROJECT_ID}`);
            const data = await res.json();
            if (data.running_project_ids) {
                updateSidebarIndicators(data.running_project_ids);
            }
            if (data.storyboards !== undefined || data.capcut_projects !== undefined) {
                updateRightPanel(data.storyboards || [], data.capcut_projects || []);
            }
        } catch (_) {}
    }

    // 우측 패널 동적 갱신
    function updateRightPanel(storyboards, capcutProjects) {
        const panel = document.querySelector('.chat-right-panel');
        if (!panel) return;

        // 기존 스토리보드/캡컷 섹션 제거
        panel.querySelectorAll('.panel-section').forEach(el => el.remove());

        // 스토리보드 섹션
        if (storyboards.length > 0) {
            const sec = document.createElement('div');
            sec.className = 'panel-section';
            sec.innerHTML = '<div class="panel-section-title">스토리보드</div>';
            for (const sb of storyboards) {
                const a = document.createElement('a');
                a.href = '#';
                a.className = 'sidebar-item sb-preview-trigger';
                a.dataset.apiUrl = sb.url + 'api/';
                a.dataset.detailUrl = sb.url;
                a.dataset.title = sb.title;
                a.textContent = sb.title;
                a.addEventListener('click', (e) => {
                    e.preventDefault();
                    openStoryboardPreview(a.dataset.apiUrl, a.dataset.detailUrl, a.dataset.title);
                });
                sec.appendChild(a);
            }
            panel.appendChild(sec);
        }

        // CapCut 섹션
        if (capcutProjects.length > 0) {
            const sec = document.createElement('div');
            sec.className = 'panel-section';
            sec.innerHTML = '<div class="panel-section-title">CapCut 프로젝트</div>';
            for (const cp of capcutProjects) {
                const a = document.createElement('a');
                a.href = cp.url;
                a.className = 'sidebar-item capcut-download-link';
                a.textContent = cp.title;
                sec.appendChild(a);
            }
            panel.appendChild(sec);
        }
    }

    function startSidebarPolling() {
        if (sidebarPollInterval) return;
        sidebarPollInterval = setInterval(pollSidebarStatus, 10000);
    }

    // 페이지 로드 시 즉시 시작
    startSidebarPolling();

    // 스크롤 하단으로
    scrollToBottom();

    // 이미 processing 메시지가 있으면 즉시 폴링 + 인터벌 시작
    if (messagesEl.querySelector('.processing')) {
        isProcessing = true;
        updateInputArea(true);
        pollMessages();
        startPolling();
    }

    // ========================================
    // 파일 브라우저 모달
    // ========================================
    const fbModal = document.getElementById('fb-modal');
    const fbBody = document.getElementById('fb-body');
    const openFilesBtn = document.getElementById('open-files-btn');
    const fbCloseBtn = document.getElementById('fb-close');
    const fbRefreshBtn = document.getElementById('fb-refresh');
    const fbPathToggle = document.getElementById('fb-path-toggle');
    let fbShowPaths = false;

    const FB_TEXT_EXT = ['.md', '.txt', '.json', '.yaml', '.yml', '.srt'];

    openFilesBtn.addEventListener('click', () => {
        if (fbModal.style.display === 'none') {
            fbModal.style.display = '';
            loadFbTree();
        } else {
            fbModal.style.display = 'none';
        }
    });

    fbCloseBtn.addEventListener('click', () => { fbModal.style.display = 'none'; });

    fbRefreshBtn.addEventListener('click', loadFbTree);

    fbPathToggle.addEventListener('click', () => {
        fbShowPaths = !fbShowPaths;
        fbPathToggle.classList.toggle('active', fbShowPaths);
        fbBody.querySelectorAll('.fb-path').forEach(el => {
            el.style.display = fbShowPaths ? '' : 'none';
        });
    });

    async function loadFbTree() {
        fbBody.innerHTML = '<p class="fb-empty">불러오는 중...</p>';
        try {
            const res = await fetch(`/projects/${PROJECT_ID}/files/api/`);
            const data = await res.json();
            fbBody.innerHTML = '';
            let hasFiles = false;

            for (const section of ['output', 'input']) {
                const items = data[section];
                if (!items || items.length === 0) continue;
                hasFiles = true;

                const secEl = document.createElement('div');
                secEl.className = 'fb-section';
                const secTitle = document.createElement('div');
                secTitle.className = 'fb-section-label';
                secTitle.textContent = section;
                secEl.appendChild(secTitle);

                renderFbTree(items, secEl, 0);
                fbBody.appendChild(secEl);
            }

            if (!hasFiles) {
                fbBody.innerHTML = '<p class="fb-empty">파일이 없습니다.</p>';
            }
        } catch (err) {
            fbBody.innerHTML = '<p class="fb-empty">파일을 불러올 수 없습니다.</p>';
        }
    }

    function renderFbTree(items, parent, depth) {
        for (const item of items) {
            const wrap = document.createElement('div');

            if (item.is_dir) {
                const dir = document.createElement('div');
                dir.className = 'fb-item fb-dir';
                dir.style.paddingLeft = (depth * 0.8 + 0.5) + 'rem';
                dir.innerHTML = `<span class="fb-arrow">&#9654;</span><span>${fbEsc(item.name)}</span>`;

                const pathEl = document.createElement('div');
                pathEl.className = 'fb-path';
                pathEl.textContent = item.path;
                pathEl.style.paddingLeft = (depth * 0.8 + 1.8) + 'rem';
                pathEl.style.display = fbShowPaths ? '' : 'none';

                const children = document.createElement('div');
                children.style.display = 'none';

                dir.addEventListener('click', () => {
                    const open = children.style.display !== 'none';
                    children.style.display = open ? 'none' : '';
                    dir.querySelector('.fb-arrow').innerHTML = open ? '&#9654;' : '&#9660;';
                });

                wrap.appendChild(dir);
                wrap.appendChild(pathEl);
                wrap.appendChild(children);

                if (item.children && item.children.length > 0) {
                    renderFbTree(item.children, children, depth + 1);
                }
            } else {
                const file = document.createElement('div');
                file.className = 'fb-item fb-file';
                file.style.paddingLeft = (depth * 0.8 + 0.5) + 'rem';

                const ext = fbGetExt(item.name);
                const isText = FB_TEXT_EXT.includes(ext);
                const isImg = ['.png','.jpg','.jpeg','.gif','.webp','.svg'].includes(ext);
                const icon = isText ? '&#128196;' : isImg ? '&#128247;' : '&#128206;';

                file.innerHTML = `<span class="fb-icon">${icon}</span><span>${fbEsc(item.name)}</span>`;

                file.addEventListener('click', () => {
                    if (isText) {
                        window.open(`/projects/${PROJECT_ID}/content/${item.path}`, '_blank');
                    } else if (isImg) {
                        window.open(`/projects/${PROJECT_ID}/view/${item.path}`, '_blank');
                    } else {
                        window.open(`/projects/${PROJECT_ID}/files/${item.path}`, '_blank');
                    }
                });

                const pathEl = document.createElement('div');
                pathEl.className = 'fb-path';
                pathEl.textContent = item.path;
                pathEl.style.paddingLeft = (depth * 0.8 + 1.8) + 'rem';
                pathEl.style.display = fbShowPaths ? '' : 'none';

                wrap.appendChild(file);
                wrap.appendChild(pathEl);
            }

            parent.appendChild(wrap);
        }
    }

    function fbGetExt(name) {
        const i = name.lastIndexOf('.');
        return i >= 0 ? name.substring(i).toLowerCase() : '';
    }

    function fbEsc(text) {
        const d = document.createElement('div');
        d.textContent = text;
        return d.innerHTML;
    }

    // ========================================
    // 웰컴 화면 예시 버튼
    // ========================================
    document.querySelectorAll('.welcome-example').forEach(btn => {
        btn.addEventListener('click', () => {
            input.value = btn.dataset.msg;
            form.dispatchEvent(new Event('submit'));
        });
    });

    // ========================================
    // 스토리보드 인라인 프리뷰
    // ========================================
    const sbPreview = document.getElementById('sb-preview');
    const sbPreviewTitle = document.getElementById('sb-preview-title');
    const sbPreviewBody = document.getElementById('sb-preview-body');
    const sbPreviewDetail = document.getElementById('sb-preview-detail');
    const sbPreviewClose = document.getElementById('sb-preview-close');
    let sbPollTimer = null;
    let sbCurrentApiUrl = null;

    // 스토리보드 클릭 → 프리뷰 열기
    document.querySelectorAll('.sb-preview-trigger').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();
            const apiUrl = link.dataset.apiUrl;
            const detailUrl = link.dataset.detailUrl;
            const title = link.dataset.title;
            openStoryboardPreview(apiUrl, detailUrl, title);
        });
    });

    // 닫기 버튼
    sbPreviewClose.addEventListener('click', () => {
        stopSbPolling();
        sbPreview.style.display = 'none';
    });

    function stopSbPolling() {
        if (sbPollTimer) { clearInterval(sbPollTimer); sbPollTimer = null; }
        sbCurrentApiUrl = null;
    }

    async function openStoryboardPreview(apiUrl, detailUrl, title) {
        stopSbPolling();
        sbCurrentApiUrl = apiUrl;
        sbPreviewTitle.textContent = title;
        sbPreviewDetail.href = detailUrl;
        sbPreviewBody.innerHTML = '<div class="sb-preview-loading">로딩중...</div>';
        sbPreview.style.display = '';

        try {
            const res = await fetch(apiUrl);
            const data = await res.json();
            renderStoryboardPreview(data);
        } catch (err) {
            sbPreviewBody.innerHTML = '<div class="sb-preview-loading">스토리보드를 불러올 수 없습니다.</div>';
        }

        // 3초 간격 자동 갱신
        sbPollTimer = setInterval(async () => {
            if (!sbCurrentApiUrl || sbPreview.style.display === 'none') {
                stopSbPolling();
                return;
            }
            try {
                const res = await fetch(sbCurrentApiUrl);
                const data = await res.json();
                renderStoryboardPreview(data);
            } catch (_) { /* 네트워크 오류 시 다음 폴링에서 재시도 */ }
        }, 3000);
    }

    function renderStoryboardPreview(data) {
        const scenes = data.scenes || [];
        if (scenes.length === 0) {
            sbPreviewBody.innerHTML = '<div class="sb-preview-loading">씬이 없습니다.</div>';
            return;
        }

        sbPreviewBody.innerHTML = '';
        for (const scene of scenes) {
            const card = document.createElement('div');
            card.className = 'sb-scene-card';

            const imgSrc = scene.image_url || scene.image_path || '';
            const statusLabel = {completed: '완료', pending: '대기', generating: '생성중', failed: '실패'};
            const status = scene.status || 'pending';

            card.innerHTML = `
                ${imgSrc ? `<img src="${imgSrc}" alt="Scene ${scene.id}" loading="lazy" data-zoomable="true">` : '<div style="width:100%;aspect-ratio:16/9;background:var(--bg-tertiary);display:flex;align-items:center;justify-content:center;color:var(--text-muted);font-size:0.75rem;">이미지 없음</div>'}
                <div class="sb-scene-info">
                    <div class="sb-scene-number">씬 ${scene.id}</div>
                    <div class="sb-scene-text">${DOMPurify.sanitize(scene.text || scene.description || '')}</div>
                    <span class="sb-scene-status ${status}">${statusLabel[status] || status}</span>
                </div>
            `;
            sbPreviewBody.appendChild(card);
        }
    }

    // ========================================
    // 이미지 확대 모달
    // ========================================
    const imageModal = document.getElementById('image-modal');
    const imageModalImg = document.getElementById('image-modal-img');
    const imageModalClose = document.getElementById('image-modal-close');

    function openImageModal(src) {
        imageModalImg.src = src;
        imageModal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }

    function closeImageModal() {
        imageModal.style.display = 'none';
        imageModalImg.src = '';
        document.body.style.overflow = '';
    }

    // 닫기 버튼 클릭
    imageModalClose.addEventListener('click', (e) => {
        e.stopPropagation();
        closeImageModal();
    });

    // 배경(오버레이) 클릭 시 닫기
    imageModal.addEventListener('click', (e) => {
        if (e.target === imageModal) {
            closeImageModal();
        }
    });

    // 이미지 클릭 시 닫기 방지 (이미지 자체 클릭은 닫지 않음)
    imageModalImg.addEventListener('click', (e) => {
        e.stopPropagation();
        closeImageModal();
    });

    // ESC 키로 닫기
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && imageModal.style.display !== 'none') {
            closeImageModal();
        }
    });

    // 스토리보드 이미지 클릭 이벤트 (이벤트 위임)
    sbPreviewBody.addEventListener('click', (e) => {
        const img = e.target.closest('img[data-zoomable]');
        if (img && img.src) {
            openImageModal(img.src);
        }
    });
})();
