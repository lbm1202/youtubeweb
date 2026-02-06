# YouTube 자동화 프로젝트

> **반드시 한국어로 응답할 것.** 컨텍스트 압축 후에도 이 규칙 유지.

"유튜브 만들어줘" 한마디로 대본 → TTS → SRT → 스토리보드 → 이미지까지 전체 파이프라인 자동화

## 프로젝트 구조

```
make-youtube/
├── CLAUDE.md                # 이 파일
├── .env                     # 환경변수 (API 키)
├── config.yaml              # 앱 설정
├── whisk-cookies.json       # Whisk API 쿠키 (git 제외)
│
├── .claude/skills/          # Claude Code 스킬
│   ├── setup-channel/       # 채널 설정 스킬
│   ├── make-youtube/        # 영상 제작 스킬
│   ├── write-script/        # 대본 작성 스킬
│   └── draft-script/        # 대본 초안 스킬
│
├── src/                     # Python 코드
│   ├── tts/                 # TTS + SRT 생성
│   ├── image/               # 이미지 생성 (Whisk API)
│   └── capcut/              # CapCut 프로젝트 생성
│
├── channels/                # 채널별 스타일 설정
├── input/                   # 대본 입력
├── output/                  # 결과물
└── docs/                    # 문서
```

## 프로젝트 이름

> **중요**: 환경변수 `PROJECT_NAME`에 현재 프로젝트명이 설정되어 있다.
> 모든 입출력 파일은 반드시 `$PROJECT_NAME` 디렉토리 아래에 생성한다.
> 환경변수 값은 절대 출력하지 말고, 경로 구성에만 사용할 것.

## 작업 흐름

영상 제작은 반드시 아래 순서를 따른다:

```
1. 채널 설정 (/setup-channel)  ← 채널당 1회
   channels/{채널명}/ 디렉토리에 config, image-style, split-prompt 생성

2. 대본 작성 (/write-script 또는 /draft-script)  ← 영상당 1회
   input/{channel}/$PROJECT_NAME/new/{날짜}_{제목}/script.txt 생성

3. 영상 제작 (/make-youtube)  ← 영상당 1회
   TTS → SRT → 스토리보드 → 이미지 → CapCut
```

**채널이 없으면 대본을 쓸 수 없고, 대본이 없으면 영상을 만들 수 없다.**

## 스킬 사용

영상 제작 관련 요청 시 **반드시 해당 스킬의 SKILL.md를 먼저 읽고** 그대로 따를 것:
**⚠️ 각 Phase 완료 시 유저 승인 없이 다음 Phase로 넘어가지 말 것.**

| 요청 | 스킬 |
|------|------|
| 채널 생성, 채널 설정 | `.claude/skills/setup-channel/SKILL.md` |
| 유튜브 만들어줘, TTS, 이미지 등 | `.claude/skills/make-youtube/SKILL.md` |
| 대본 작성, 벤치마킹 | `.claude/skills/write-script/SKILL.md` |
| 대본 초안 작성 | `.claude/skills/draft-script/SKILL.md` |

## 파일 위치 규칙

> `$PROJECT_NAME`은 환경변수에서 읽어 사용한다. 하드코딩하지 말 것.

### 대본 (write-script → make-youtube)
```
input/{channel}/$PROJECT_NAME/
├── new/                              # 처리 대기 (write-script 결과물)
│   └── {YYMMDD_HHMM}_{제목}/
│       ├── script.txt                # 최종 대본
│       └── _analysis/                # 분석 자료
│           ├── original.txt
│           ├── structure.md
│           ├── success_factors.md
│           └── differentiation.md
│
└── archive/                          # make-youtube 완료 후 자동 이동
    └── {YYMMDD_HHMM}_{제목}/
```

### 출력 (make-youtube 결과물)
```
output/{channel}/$PROJECT_NAME/
├── {YYMMDD_HHMM}_{제목}/             # 제작 완료, 업로드 대기
│   ├── audio.mp3
│   ├── subtitle.srt
│   ├── images/
│   └── _intermediate/
│
└── uploaded/                         # 업로드 완료 (수동 이동)
    └── {YYMMDD_HHMM}_{제목}/
```

## 채널 스타일

채널별 설정은 `channels/{channel-name}/` 디렉토리에 정의:
```
channels/{channel-name}/
├── config.md              # 기본 설정 (TTS, 자막, 스토리보드)
├── split-prompt.md        # 자막 분할 프롬프트
├── image-style.md         # 이미지 스타일, 캐릭터
├── script-structure1.md   # [선택] 대본 구조 (여러 개: script-structure2.md, ...)
└── topics.md              # [선택] 콘텐츠 주제 백로그
```

## 설정

### .env
```
ELEVENLABS_API_KEY=...
ELEVENLABS_VOICE_ID=...
WHISK_MODE=unofficial
```

### config.yaml
```yaml
storyboard:
  scene_duration:
    intro: 5
    body: 8
    outro: 7

image:
  aspect_ratio: "16:9"
  art_style: ""           # 채널에서 정의
  background_style: ""    # 채널에서 정의
  negative_prompt: "text, numbers, watermark, ..."
```

