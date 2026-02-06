# 채널 템플릿

새 채널 추가 시 이 디렉토리 구조를 따르세요.

## 디렉토리 구조

```
channels/{채널명}/
├── config.md              # [필수] 기본 정보 + TTS/자막 설정
├── image-style.md         # [필수] 이미지 화풍 + 캐릭터 정의
├── split-prompt.md        # [필수] 자막 분할 규칙
├── topics.md              # [선택] 콘텐츠 주제 백로그
├── script-structure1.md    # [선택] 대본 구조 템플릿 (여러 개 가능: script-structure2.md, ...)
└── characters/            # [선택] 캐릭터 이미지 에셋
    └── {캐릭터명}.png
```

---

## config.md 템플릿

```markdown
# {채널명}

## 기본 정보

- **ID**: channel-id
- **유형**: 스토리형 / 정보제공형 / 교육형
- **타겟**: 20-30대 직장인
- **톤앤매너**: 친근한 / 전문적인

---

## TTS 설정

- **speed**: 1.0
- **stability**: 0.5
- **similarity_boost**: 0.75

## 무음 압축

- **min_silence**: 0.8
- **target_silence**: 0.2

## 자막 설정

- **max_chars**: 27
```

---

## image-style.md 템플릿

```markdown
# 이미지 스타일

## 화풍 (art_style)
모든 이미지에 적용되는 기본 화풍.
\```
minimalist black line art, simple cartoon illustration style
\```

## 금지 요소 (banned_elements)
프롬프트 끝에 "no {element}" 형태로 추가됨.
\```
text, letters, words, numbers, charts, graphs
\```

## 비율
- **aspect_ratio**: 16:9

---

# 캐릭터 스타일 (선택)

스토리형 채널에서 동일 인물이 반복 등장할 때 일관성 유지용.
캐릭터가 없으면 이 섹션 삭제.

## 영어 프롬프트 (character_prompt)
\```
korean man in early 30s, average build, round glasses, messy brown hair, gentle expression
\```
```

---

## split-prompt.md 템플릿

```markdown
# 자막 분할 프롬프트

{채널명} 채널용.

## 핵심 원칙 (우선순위순)

1. **파트 수 최소화가 최우선** - 2파트로 되면 3파트로 나누지 마라
2. **max_chars: 28** (공백 제외, 절대 초과 금지)
3. **min_chars: 12** (12자 미만 파트는 인접 파트와 합치기)

## 절대 끊지 말 것

| 패턴 | 예시 |
|------|------|
| 숫자+단위 | 삼천억 달러, 오십퍼센트 |
| 부사+동사 | 급격히 상승했습니다 |

## 자연스러운 분할 지점

- 문장 부호 뒤: 쉼표(,), 마침표(.)
- 접속사 앞: 그런데, 하지만, 그래서, 결국
- 조사 뒤: ~은/는, ~이/가, ~을/를 다음
```

---

## topics.md 템플릿

```markdown
# 주제 백로그

## 주제 1: {제목}
- **핵심 서사**: ...
- **타임라인**: ...
- **핵심 숫자**: ...
- **참고**: [링크](url)
```
