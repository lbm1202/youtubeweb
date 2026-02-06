# TODO

## make-youtube 스킬 수정사항

- [ ] **output 폴더명 한국 시간 기준으로 생성**
  - 형식: `yymmdd_hhmm_간단제목`
  - 한국 현재시간(KST, UTC+9) 기준으로 타임스탬프 생성

- [x] **script 가져올 때 형식 변환** → SKILL.md 초기화 섹션에 규칙 추가
  - 글 내용은 절대 바꾸지 않기
  - 제목 빼기
  - 글 나누는 선(---) 빼기
  - 타임코드 + 섹션 헤더 빼기
  - 딱 글만 가져오기
  - 문단이 바뀔 때만 개행, 그 외에는 띄어쓰기로 연결

---

## TTS 비용 절감
- [ ] **ElevenLabs → Gemini TTS + Whisper 전환** - 80~90% 비용 절감
  - [x] Gemini TTS API 테스트 완료 (`src/tts/test_gemini_tts.py`)
  - [x] Whisper API 타임스탬프 추출 테스트 완료 (`src/tts/test_whisper_alignment.py`)
  - [ ] `generate_tts.py`에 Gemini TTS 옵션 추가
  - [ ] Whisper alignment → ElevenLabs 형식 변환 통합
  - [ ] `.env`에 `TTS_PROVIDER=gemini|elevenlabs` 설정 추가

### 비용 비교 (10분 영상 기준)
| 방식 | TTS | Alignment | 총 비용 |
|------|-----|-----------|--------|
| ElevenLabs | $0.50 | 포함 | **$0.50** |
| Gemini Flash + Whisper | $0 (무료) | $0.06 | **$0.06** |
| Gemini Pro + Whisper | $0.16 | $0.06 | **$0.22** |

### API 키 (`.env`)
```
GOOGLE_API_KEY=...      # aistudio.google.com/apikey
OPENAI_API_KEY=...      # platform.openai.com/api-keys (Whisper용)
```

## 이미지/비디오 생성
- [ ] **Grok 내부 API로 이미지→동영상 생성** - grok.com 비공식 API 역공학, 쿠키 인증 방식
- [ ] Whisk 쿠키 자동 갱신 skill - Playwright로 Chrome 프로필에서 쿠키 추출 자동화

## CapCut 연동
- [ ] 이미지 복사 없이 CapCut 연동 - 예전 작동했던 git 커밋 참고, 권한 문제 해결

## UI/UX
- [ ] 스토리보드 뷰어 고도화 - 세로 레이아웃, 보기 편하게 개선

## tts_map.json 새 구조 적용 (긴급)

기존 `number_map.json` → `tts_map.json`으로 구조 변경됨. 관련 Python 스크립트 수정 필요.

### 새 구조
```json
{
  "mappings": [
    {
      "original_sentence": "의존도가 40%대에서 7%대로 곤두박질쳤어요.",
      "conversions": [
        {
          "original": "40%대에서",
          "reading": "사십 퍼센트대에서",
          "reading_context": "의존도가 사십 퍼센트대에서 칠 퍼센트대로"
        },
        {
          "original": "7%대로",
          "reading": "칠 퍼센트대로",
          "reading_context": "사십 퍼센트대에서 칠 퍼센트대로 곤두박질쳤어요"
        }
      ]
    }
  ]
}
```

### 수정 필요한 파일

- [x] **`src/tts/add_sentence_idx.py` 수정**
  - 기존: `mappings[].korean_context`로 sentences.json 검색
  - 변경: `mappings[].conversions[].reading_context`로 검색
  - 각 conversion에 `sentence_idx` 추가
  - 입력: `tts_map.json`, `sentences.json`
  - 출력: `tts_map.json` (sentence_idx 추가됨)

- [x] **`src/tts/create_srt.py` 수정**
  - 기존: `--number-map` 옵션, `korean` → `arabic` 치환
  - 변경: `--tts-map` 옵션, `reading` → `original` 치환
  - `sentence_idx`로 해당 문장의 conversions 찾기
  - 각 conversion의 `reading`을 `original`로 역변환
  - 입력: `sentences.json`, `split.json`, `tts_map.json`
  - 출력: `subtitle_raw.srt`

- [x] **`src/tts/apply_tts_map.py` 신규 생성**
  - tts_map.json 적용하여 TTS용 대본 생성
  - `original` → `reading` 치환 (예: "40%대에서" → "사십 퍼센트대에서")
  - 입력: `script.txt`, `tts_map.json`
  - 출력: `tts_script.txt`

### 역변환 로직 (create_srt.py)
```python
# 자막 텍스트에서 reading → original 치환
# 예: "사십 퍼센트대에서" → "40%대에서"

def get_conversions_for_sentence(tts_map, sentence_idx):
    for mapping in tts_map["mappings"]:
        for conv in mapping["conversions"]:
            if conv.get("sentence_idx") == sentence_idx:
                yield conv

def replace_reading_to_original(text, conversions):
    for conv in conversions:
        text = text.replace(conv["reading"], conv["original"])
    return text
```

---

## 아키텍처
- [ ] Claude 작업 Agent 분리 - 메인 파이프라인 단순화 + 재사용성 향상
  - [ ] 문장 분할 agent (split-sentences) - 15자 제한, 의미 단위 분할 규칙
  - [ ] TTS 변환 agent (tts-conversion) - 숫자/영어→한글 변환 + 매핑 저장
  - [ ] 스토리보드 생성 agent (create-storyboard) - 씬 분리 + 프롬프트 생성
