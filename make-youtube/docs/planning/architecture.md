---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
status: 'complete'
completedAt: '2026-01-31'
inputDocuments:
  - path: '/Users/nossi/workspace/_bmad-output/planning-artifacts/prd.md'
    type: 'prd'
    description: 'AI YouTube Automation SaaS PRD - 40-50대 대상 영상 자동화'
workflowType: 'architecture'
project_name: 'AI YouTube Automation SaaS'
user_name: 'Nossi'
date: '2026-01-31'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Project Context Analysis

### Requirements Overview

**Functional Requirements:**
- 40 FRs across 8 capability areas
- Core complexity in video generation pipeline (11 FRs)
- Credit system with transactional requirements (5 FRs)
- Admin dashboard for operations (5 FRs)

**Non-Functional Requirements:**
- Performance: 6분 영상 → 12분 내 완료, 폴링 응답 1초 이내
- Security: OAuth 2.0, API 키 서버 전용, HTTPS
- Scalability: MVP 동시 10작업, 워커 수평 확장
- Reliability: 외부 API 3회 재시도, 실패 시 자동 환불

**Scale & Complexity:**
- Primary domain: Full-stack Web (SPA + API + Worker)
- Complexity level: Medium-High
- Estimated architectural components: 6개 (Frontend, API, Worker, Queue, Storage, Admin)

### Technical Constraints & Dependencies

| 제약사항 | 영향 |
|---------|-----|
| Claude CLI 동시 세션 제한 | 큐 시스템 필수, 워커 풀 관리 |
| Whisk API (쿠키 기반) | 쿠키 풀 관리, 순환 로직 |
| 장시간 작업 (10-20분) | 폴링 기반 상태 확인, 중간 저장 |
| 외부 API 의존도 높음 | 재시도 로직, 장애 격리, 부분 결과 허용 |

### Cross-Cutting Concerns Identified

- **Authentication**: 모든 API 호출에 OAuth 토큰 검증
- **Credit Management**: 작업 시작 전 잔액 확인, 단계별 차감, 실패 환불
- **Error Handling**: 외부 API 실패 → 재시도 → 사용자 알림 → 관리자 에스컬레이션
- **Job Queue**: 작업 생성 → 큐 등록 → 워커 할당 → 상태 업데이트
- **Logging/Audit**: 작업별 로그, 관리자 조회용

## Starter Template Evaluation

### Primary Technology Domain
Full-stack Web: SPA Frontend + Python API + Worker

### Technology Stack Selected

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| Frontend | Vite + React + TypeScript + Tailwind | SPA에 적합, 빠른 빌드, 타입 안전성 |
| Backend | FastAPI + SQLAlchemy | Python 비동기, 자동 문서화, 타입 검증 |
| Database | PostgreSQL | 안정성, AWS RDS 지원 |
| Queue | Celery + Redis | Python 네이티브, 재시도/동시성 관리 |
| Deploy | AWS (EC2/ECS + RDS + ElastiCache) | 확장성, 관리형 서비스 |

### Initialization Commands

**Frontend:**
```bash
npm create vite@latest frontend -- --template react-ts
cd frontend && npm install -D tailwindcss postcss autoprefixer
```

**Backend:**
```bash
pip install fastapi uvicorn sqlalchemy alembic celery redis pydantic-settings
```

### Architectural Decisions from Stack

- **Monorepo 구조**: /frontend, /backend 분리
- **API 통신**: REST (FastAPI 자동 문서화)
- **상태 관리**: React Query (서버 상태) + Zustand (클라이언트 상태)
- **인증**: OAuth 2.0 (python-jose + httpx)
- **환경 설정**: pydantic-settings (.env 파일)

## Core Architectural Decisions

### Data Architecture

| 결정 | 선택 | 근거 |
|-----|-----|-----|
| Database | PostgreSQL (AWS RDS) | 안정성, 트랜잭션, AWS 관리형 |
| File Storage | AWS S3 | 확장성, CDN 연동, 저렴한 비용 |
| Caching | Redis (ElastiCache) | Celery 브로커 겸용, 세션/임시데이터 |
| Migrations | Alembic | SQLAlchemy 네이티브 |

### Authentication & Security

| 결정 | 선택 | 근거 |
|-----|-----|-----|
| OAuth Library | authlib | Google, Kakao 통합 지원 |
| JWT Handling | python-jose | FastAPI 권장 |
| API Key Storage | AWS Secrets Manager | 프로덕션 보안, .env는 개발용 |
| CORS | FastAPI CORSMiddleware | 프론트엔드 도메인만 허용 |

### API & Communication

| 결정 | 선택 | 근거 |
|-----|-----|-----|
| API Style | REST | FastAPI 자동 문서화, 단순함 |
| Polling Interval | 5초 | 서버 부하 vs 반응성 균형 |
| Error Format | `{error, message, detail}` | 일관된 에러 처리 |

**에러 응답 표준:**
```json
{
  "error": "ERROR_CODE",
  "message": "사용자 친화적 메시지",
  "detail": {}
}
```

**폴링 응답 표준:**
```json
{
  "status": "pending|processing|completed|failed",
  "step": "current_step_name",
  "progress": 0-100,
  "message": "진행 상태 메시지"
}
```

### Frontend Architecture

| 결정 | 선택 | 근거 |
|-----|-----|-----|
| UI Components | shadcn/ui | Tailwind 기반, 커스터마이징 용이 |
| State (Server) | React Query | 캐싱, 폴링, 자동 리페치 |
| State (Client) | Zustand | 단순함, 보일러플레이트 적음 |
| Routing | React Router | SPA 표준 |

### Infrastructure & Deployment

| AWS 서비스 | 용도 |
|-----------|-----|
| EC2 or ECS | API 서버 + Celery Worker |
| RDS | PostgreSQL |
| ElastiCache | Redis (큐 브로커 + 캐시) |
| S3 | 파일 저장 (zip, 이미지) |
| CloudFront | 정적 파일 CDN |
| Secrets Manager | API 키 관리 |

| 결정 | 선택 | 근거 |
|-----|-----|-----|
| CI/CD | GitHub Actions | 무료, GitHub 통합 |
| Container | Docker | 일관된 환경, ECS 배포 |
| Logging | CloudWatch | AWS 통합 |
| Monitoring | CloudWatch Metrics | MVP 단계 단순화 |

## Implementation Patterns & Consistency Rules

### 기존 프로젝트 스타일 준수

기존 `make-youtube` 코드 스타일을 유지하여 코드 이식 용이성 확보.

### Naming Patterns

**Python Backend (기존 스타일 유지):**
```python
# 함수/변수: snake_case + 타입 힌트
def get_credit_info() -> dict | None:
    """한글 docstring"""

def generate_tts_chunked(text: str, output_dir: Path) -> tuple[Path, Path]:

# 클래스: PascalCase
class Whisk:
class JobService:

# 상수: UPPER_CASE
MAX_CHUNK_CHARS = 2500
API_KEY = os.getenv("ELEVENLABS_API_KEY")

# Path 객체 사용
from pathlib import Path
output_dir = Path(args.output_dir)
```

**Database (snake_case):**
```
테이블: users, jobs, channels (복수형)
컬럼: user_id, created_at, is_active
```

**API (snake_case, 복수형):**
```
GET  /api/v1/users
POST /api/v1/jobs
GET  /api/v1/jobs/{job_id}/status
```

**React Frontend (camelCase + PascalCase):**
```
컴포넌트: UserCard.tsx (PascalCase)
훅: useJobStatus.ts (camelCase)
변수: userId, jobStatus (camelCase)
```

### Structure Patterns

**Backend (기존 pipeline 구조 반영):**
```
backend/
├── app/
│   ├── main.py
│   ├── routers/
│   │   ├── users.py
│   │   ├── jobs.py
│   │   └── channels.py
│   ├── models/
│   ├── schemas/
│   ├── services/
│   └── workers/              # 기존 pipeline 코드 이식
│       ├── tts/              # tts-pipeline →
│       │   ├── generate_tts.py
│       │   ├── create_srt.py
│       │   └── ...
│       ├── image/            # image-pipeline →
│       │   ├── whisk_api/    # 기존 패키지 구조 유지
│       │   │   ├── client.py
│       │   │   ├── media.py
│       │   │   └── ...
│       │   └── generate_images.py
│       ├── storyboard/
│       └── capcut/
├── config.yaml               # 기존 설정 파일 형식
├── tests/
└── alembic/
```

**Frontend:**
```
frontend/src/
├── components/
│   └── ui/                   # shadcn
├── pages/
├── hooks/
├── services/
├── stores/
└── utils/
```

### Config Patterns

**config.yaml (기존 형식 유지):**
```yaml
validation:
  enabled: true
  threshold: 6
  max_attempts: 3

tts:
  speed: 1.0
  model_id: eleven_v3

whisk:
  max_concurrent: 3
  max_retries: 2
```

**환경변수 (.env):**
```
ELEVENLABS_API_KEY=xxx
DATABASE_URL=xxx
REDIS_URL=xxx
```

### API Response Patterns

**성공:**
```json
{
  "data": { ... },
  "meta": { "timestamp": "2026-01-31T12:00:00Z" }
}
```

**에러:**
```json
{
  "error": "INSUFFICIENT_CREDIT",
  "message": "크레딧이 부족합니다",
  "detail": { "required": 10, "current": 5 }
}
```

**폴링:**
```json
{
  "status": "processing",
  "step": "image_generation",
  "progress": 60,
  "message": "이미지 생성 중 (3/5)"
}
```

### Code Migration Rules

**기존 코드 이식 시:**
1. `tts-pipeline/*.py` → `backend/app/workers/tts/`
2. `image-pipeline/` → `backend/app/workers/image/`
3. `whisk_api/` 패키지 구조 그대로 유지
4. `config.yaml` 형식 유지, DB 설정과 병합
5. 기존 함수 시그니처/타입 힌트 유지

## Project Structure & Boundaries

### Complete Project Directory Structure

```
youtube-automation-saas/
├── README.md
├── docker-compose.yml
├── .gitignore
├── .github/
│   └── workflows/
│       ├── ci.yml
│       └── deploy.yml
│
├── frontend/                      # Vite + React SPA
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── .env.example
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── components/
│       │   ├── ui/               # shadcn/ui
│       │   ├── layout/           # Header, Sidebar, Footer
│       │   ├── job/              # JobCard, JobProgress, JobList
│       │   ├── channel/          # ChannelForm, ChannelList
│       │   └── auth/             # LoginButton, UserMenu
│       ├── pages/
│       │   ├── HomePage.tsx
│       │   ├── DashboardPage.tsx
│       │   ├── JobPage.tsx
│       │   ├── ChannelPage.tsx
│       │   ├── CreditPage.tsx
│       │   └── AdminPage.tsx
│       ├── hooks/
│       │   ├── useAuth.ts
│       │   ├── useJobStatus.ts   # 폴링 로직
│       │   └── useCredits.ts
│       ├── services/
│       │   └── api.ts            # API 호출
│       ├── stores/
│       │   └── authStore.ts      # Zustand
│       └── utils/
│
├── backend/                       # FastAPI
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── config.yaml               # 기존 형식 유지
│   ├── .env.example
│   ├── alembic.ini
│   ├── alembic/
│   │   └── versions/
│   ├── app/
│   │   ├── main.py               # FastAPI 앱
│   │   ├── config.py             # pydantic-settings
│   │   ├── database.py           # SQLAlchemy
│   │   ├── routers/
│   │   │   ├── auth.py           # OAuth 콜백
│   │   │   ├── users.py
│   │   │   ├── jobs.py           # 작업 생성/조회
│   │   │   ├── channels.py       # 채널 설정
│   │   │   ├── credits.py        # 크레딧 조회/결제
│   │   │   └── admin.py
│   │   ├── models/               # SQLAlchemy 모델
│   │   │   ├── user.py
│   │   │   ├── job.py
│   │   │   ├── channel.py
│   │   │   └── credit.py
│   │   ├── schemas/              # Pydantic 스키마
│   │   │   ├── user.py
│   │   │   ├── job.py
│   │   │   └── ...
│   │   ├── services/             # 비즈니스 로직
│   │   │   ├── auth_service.py
│   │   │   ├── job_service.py
│   │   │   └── credit_service.py
│   │   └── workers/              # Celery 태스크 (기존 코드 이식)
│   │       ├── tasks.py          # Celery 태스크 정의
│   │       ├── tts/              # tts-pipeline 이식
│   │       │   ├── generate_tts.py
│   │       │   ├── create_srt.py
│   │       │   ├── remove_silence.py
│   │       │   └── ...
│   │       ├── image/            # image-pipeline 이식
│   │       │   ├── whisk_api/    # 기존 구조 그대로
│   │       │   │   ├── client.py
│   │       │   │   ├── media.py
│   │       │   │   ├── pool.py
│   │       │   │   └── ...
│   │       │   └── generate_images.py
│   │       ├── storyboard/
│   │       │   └── generate_storyboard.py
│   │       └── capcut/
│   │           ├── generate_capcut.py
│   │           └── generate_capcut_portable.py
│   └── tests/
│       ├── conftest.py
│       ├── test_routers/
│       └── test_workers/
│
└── infra/                         # AWS 인프라
    ├── Dockerfile.backend
    ├── Dockerfile.worker
    └── terraform/
```

### Architectural Boundaries

**API Boundaries:**

| Endpoint | 역할 | Auth |
|----------|-----|------|
| `/api/v1/auth/*` | OAuth 로그인/콜백 | Public |
| `/api/v1/users/*` | 사용자 정보 | User |
| `/api/v1/jobs/*` | 작업 생성/조회/상태 | User |
| `/api/v1/channels/*` | 채널 설정 CRUD | User |
| `/api/v1/credits/*` | 크레딧 조회/결제 | User |
| `/api/v1/admin/*` | 관리자 기능 | Admin |

**Service Boundaries:**
```
[Frontend SPA]
      ↓ REST API (JSON)
[FastAPI Routers]
      ↓
[Services] ←→ [Database]
      ↓ Celery Task
[Workers] → [Redis Queue]
      ↓
[External APIs: ElevenLabs, Whisk]
      ↓
[S3 Storage]
```

**Data Flow:**
```
1. 사용자 → 대본 입력 → POST /api/v1/jobs
2. API → Job 생성 → Celery 큐에 태스크 등록
3. Worker → TTS → SRT → Storyboard → Images → CapCut
4. 각 단계 완료 → Job 상태 업데이트 (DB)
5. 프론트 → 5초 폴링 → GET /api/v1/jobs/{id}/status
6. 완료 → S3 URL 반환 → 다운로드
```

### Requirements to Structure Mapping

| PRD 기능 영역 | Backend | Frontend |
|-------------|---------|----------|
| 사용자 관리 (FR1-4) | `routers/auth.py`, `routers/users.py` | `pages/DashboardPage.tsx` |
| 채널 설정 (FR5-8) | `routers/channels.py`, `models/channel.py` | `pages/ChannelPage.tsx` |
| 영상 생성 (FR9-19) | `routers/jobs.py`, `workers/*` | `pages/JobPage.tsx` |
| 진행 상태 (FR20-22) | `routers/jobs.py` (status endpoint) | `hooks/useJobStatus.ts` |
| 결과물/다운로드 (FR23-26) | `routers/jobs.py`, S3 | `components/job/DownloadButton.tsx` |
| 크레딧 시스템 (FR27-31) | `routers/credits.py`, `services/credit_service.py` | `pages/CreditPage.tsx` |
| 에러 처리 (FR32-35) | 각 router + worker | `components/ErrorBoundary.tsx` |
| 관리자 (FR36-40) | `routers/admin.py` | `pages/AdminPage.tsx` |

## Architecture Validation Results

### Coherence Validation ✅

| 항목 | 상태 | 비고 |
|-----|:----:|-----|
| Tech Stack 호환성 | ✅ | FastAPI + Celery + Redis 잘 맞음 |
| 버전 호환성 | ✅ | Python 3.11+, React 18+ |
| 패턴 일관성 | ✅ | 기존 코드 스타일 유지 |
| 구조 정합성 | ✅ | 기존 pipeline → workers 이식 가능 |

### Requirements Coverage ✅

**Functional Requirements (40 FRs):**

| PRD 기능 영역 | 아키텍처 지원 | 위치 |
|--------------|:------------:|------|
| 사용자 관리 (FR1-4) | ✅ | `routers/auth.py`, `routers/users.py` |
| 채널 설정 (FR5-8) | ✅ | `routers/channels.py`, `models/channel.py` |
| 영상 생성 (FR9-19) | ✅ | `workers/*` (기존 코드 이식) |
| 진행 상태 (FR20-22) | ✅ | `jobs.py` status endpoint + 폴링 |
| 결과물/다운로드 (FR23-26) | ✅ | S3 + presigned URL |
| 크레딧 시스템 (FR27-31) | ✅ | `services/credit_service.py` |
| 에러 처리 (FR32-35) | ✅ | Celery 재시도 + 에러 스키마 |
| 관리자 기능 (FR36-40) | ✅ | `routers/admin.py` |

**Non-Functional Requirements:**

| NFR | 지원 방법 |
|-----|---------|
| 성능 (6분→12분) | Celery 비동기 + 이미지 병렬 생성 |
| 보안 (OAuth, HTTPS) | authlib + FastAPI CORS |
| 확장성 (동시 10작업) | Celery worker 수평 확장 |
| 연동 안정성 | 재시도 로직 (max_retries=3) |

### Implementation Readiness ✅

**Decision Completeness:** 모든 critical 결정 문서화됨
**Structure Completeness:** 전체 디렉토리 구조 정의됨
**Pattern Completeness:** 네이밍, 구조, API 패턴 정의됨

### Gap Analysis

**Critical Gaps:** 없음

**Important Gaps (Epics에서 해결 예정):**
- DB 스키마 상세 (테이블/컬럼 정의)
- 결제 연동 상세 (토스/카카오페이 플로우)

### Architecture Completeness Checklist

- [x] 프로젝트 컨텍스트 분석
- [x] 기술 스택 선정 (버전 포함)
- [x] 코어 아키텍처 결정
- [x] 구현 패턴 정의 (기존 코드 스타일)
- [x] 프로젝트 구조 정의
- [x] 요구사항 → 구조 매핑
- [x] API 경계 정의
- [x] 데이터 플로우 정의

### Architecture Readiness Assessment

**Overall Status:** ✅ READY FOR IMPLEMENTATION

**Confidence Level:** High

**Key Strengths:**
- 기존 make-youtube 코드 재사용 가능
- 검증된 파이프라인 로직
- 명확한 서비스 경계

**First Implementation Priority:**
1. 프로젝트 초기화 (frontend, backend 디렉토리)
2. 기존 pipeline 코드 workers/로 이식
3. DB 스키마 정의 및 마이그레이션
4. OAuth 인증 플로우 구현

