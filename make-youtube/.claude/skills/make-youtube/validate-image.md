# 이미지 검증 프롬프트

생성된 이미지가 프롬프트 의도와 맞는지 검증합니다.

## 사용 시점
- Step 8: 이미지 검증

## 입력
- 생성된 이미지 (base64 또는 파일 경로)
- 원본 프롬프트 (영어)
- 씬 정보 (summary, 요구사항)

## 출력
- 점수 (1-10)
- 문제점 설명
- 재생성 필요 여부

---

## 프롬프트

다음 이미지를 프롬프트 및 요구사항과 비교하여 검증해주세요.

### 검증 기준

#### 1. 피사체 일치 (40%)
- 요청한 인물/캐릭터가 있는가?
- 요청한 오브젝트가 있는가?
- 위치/구도가 맞는가?

#### 2. 분위기/스타일 일치 (30%)
- 요청한 화풍인가? (지브리, 수채화 등)
- 분위기가 맞는가? (따뜻한, 차가운 등)
- 색감이 맞는가?

#### 3. 금지 요소 확인 (20%)
- 텍스트/글자가 있는가? → 있으면 감점
- 숫자/그래프가 있는가? → 있으면 감점
- 부적절한 요소가 있는가?

#### 4. 품질 (10%)
- 해상도/선명도
- 구도의 안정성
- 전체적인 완성도

### 점수 기준

| 점수 | 설명 |
|------|------|
| 9-10 | 완벽함. 프롬프트 의도 정확히 반영 |
| 7-8 | 좋음. 사소한 차이만 있음 |
| 5-6 | 보통. 수용 가능하나 개선 여지 있음 |
| 3-4 | 미흡. 주요 요소 누락 또는 잘못됨 |
| 1-2 | 실패. 프롬프트와 전혀 다름 |

### 출력 형식

```json
{
  "score": 7,
  "subject_match": {
    "score": 8,
    "details": "주인공과 카페 배경 잘 표현됨"
  },
  "style_match": {
    "score": 7,
    "details": "지브리 스타일이나 색감이 조금 어두움"
  },
  "forbidden_elements": {
    "score": 10,
    "details": "텍스트/숫자 없음"
  },
  "quality": {
    "score": 8,
    "details": "선명하고 구도 안정적"
  },
  "issues": [
    "색감이 요청보다 어두움",
    "캐릭터 표정이 너무 진지함"
  ],
  "recommendation": "pass",
  "suggested_prompt_fix": null
}
```

### recommendation 값

- `pass`: 통과, 재생성 불필요
- `regenerate`: 재생성 필요 (점수 < threshold)
- `manual_review`: 수동 검토 필요 (애매한 경우)

### suggested_prompt_fix

재생성이 필요한 경우, 개선된 프롬프트 제안:

```json
{
  "suggested_prompt_fix": "young woman with gentle smile working on laptop by cafe window, warm golden afternoon sunlight, cozy atmosphere, ghibli style illustration, soft warm pastel colors, peaceful relaxed mood"
}
```

---

## 검증 임계값

config.yaml의 `validation.threshold` 설정에 따름 (기본값: 6)

- score >= threshold → pass
- score < threshold → regenerate
