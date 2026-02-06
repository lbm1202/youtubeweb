# make-youtube

유튜브 영상 제작 자동화 파이프라인. 대본 하나로 TTS, 자막, 스토리보드, 이미지까지 자동 생성.

## 주요 기능

- **TTS 생성**: ElevenLabs eleven_v3 모델로 자연스러운 한국어 음성
- **자막 생성**: 문장 단위 분할 + 30fps 프레임 스냅
- **무음 압축**: 긴 무음 구간 자동 단축
- **이미지 생성**: Google Whisk (Imagen 3.5)로 씬별 이미지
- **스토리보드 뷰어**: HTML로 결과물 미리보기

## 설치

```bash
# 클론
git clone https://github.com/nossidev/make-youtube.git
cd make-youtube

# 가상환경
python3 -m venv venv
source venv/bin/activate

# 의존성
pip install -r src/tts/requirements.txt
pip install -r src/image/whisk_api/requirements.txt
```

## 설정

```bash
# .env 파일 생성
cp .env.example .env
```

`.env` 파일 편집:
```
ELEVENLABS_API_KEY=your_api_key
ELEVENLABS_VOICE_ID=your_voice_id
ELEVENLABS_MODEL_ID=eleven_v3
```

Whisk 쿠키 설정 (`whisk-cookies.json`):
```json
{
  "accounts": [
    {
      "name": "main",
      "email": "your@email.com",
      "cookie": "쿠키값..."
    }
  ]
}
```

## 사용법

### 1. 대본 준비

`input/{채널명}/{대본명}.txt`에 대본 저장

### 2. 전체 파이프라인 실행 (Claude Code)

```
/make-youtube 채널명 대본명
```

### 3. 개별 실행

```bash
# TTS 생성
python src/tts/generate_tts.py input/채널/대본.txt output/

# SRT 생성
python src/tts/create_srt.py output/alignment.json output/output.srt

# 무음 압축
python src/tts/remove_silence.py output/output.mp3 output/output.srt output/trimmed.mp3 output/trimmed.srt

# 프레임 스냅
python src/tts/align_to_frames.py output/trimmed.srt output/final.srt

# 이미지 생성
python src/image/generate_images.py output/storyboard.json
```

## 프로젝트 구조

```
make-youtube/
├── src/
│   ├── tts/               # TTS + SRT 생성
│   ├── image/             # 이미지 생성 (Whisk API)
│   └── capcut/            # CapCut 프로젝트 생성
├── channels/              # 채널별 스타일 설정
├── .claude/skills/        # Claude Code 자동화
├── input/                 # 대본 입력
└── output/                # 결과물 (git 제외)
```

## 출력물

```
output/{채널}/{타임스탬프}_{대본명}/
├── output.mp3           # TTS 원본
├── output_trimmed.mp3   # 무음 압축
├── output_final.srt     # 최종 자막
├── storyboard.json      # 스토리보드 데이터
├── storyboard.html      # 뷰어
└── images/              # 생성된 이미지
    ├── scene_001.png
    ├── scene_002.png
    └── ...
```

## API 키 발급

- **ElevenLabs**: https://elevenlabs.io
- **Whisk**: https://labs.google/fx/tools/whisk (쿠키 기반)

## TODO

[TODO.md](TODO.md) 참고

## 라이선스

MIT
