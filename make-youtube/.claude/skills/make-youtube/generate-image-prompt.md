# 이미지 프롬프트 생성

씬 정보를 바탕으로 이미지 생성용 영어 프롬프트를 작성합니다.

## 사용 시점
- Step 6: 이미지 프롬프트 생성

## 입력
- 씬 정보 (summary, entities_used)
- 채널 스타일 (화풍, 분위기, 색감, 공통 프롬프트)
- 엔티티 정보 (캐릭터/장소/오브젝트 상세)

## 출력
- 한글 프롬프트 (검토용)
- 영어 프롬프트 (Whisk API용)

---

## 프롬프트

다음 씬에 대한 이미지 생성 프롬프트를 작성해주세요.

### ⚠️ 절대 금지 사항

1. **텍스트/글자 금지**
   - 간판, 책 제목, 라벨 등 글자가 보이는 요소 X
   - "with text", "showing numbers" 등 X

2. **숫자/통계 금지**
   - 그래프, 차트, 숫자 표시 X
   - 대신 시각적 은유 사용 (많음 → 가득 찬, 적음 → 텅 빈)

3. **추상적 표현 금지**
   - "성공", "실패", "행복" 등 개념어 X
   - 구체적인 시각 장면으로 변환

### 프롬프트 구조

```
[메인 피사체] + [동작/상태] + [배경/환경] + [스타일 태그]
```

### 예시

**씬 정보:**
- summary: "주인공이 카페에서 노트북으로 작업 중"
- entities_used: ["protagonist", "cafe", "laptop"]
- 채널 스타일: 지브리 스타일, 따뜻한 분위기

**출력:**
```json
{
  "prompt_ko": "카페 창가에 앉아 노트북으로 작업하는 젊은 여성, 따뜻한 햇살이 비치는 오후, 아늑한 분위기",
  "prompt_en": "young woman working on laptop by cafe window, warm afternoon sunlight, cozy atmosphere, ghibli style illustration, soft pastel colors, peaceful mood"
}
```

### 스타일 태그 예시

#### 화풍
- ghibli style illustration
- watercolor painting
- digital art
- anime style
- realistic illustration

#### 분위기
- warm and cozy
- peaceful and calm
- dramatic lighting
- soft dreamy atmosphere

#### 색감
- soft pastel colors
- warm earth tones
- vibrant colors
- muted colors

### 캐릭터 일관성

채널에 주인공 설정이 있는 경우:
- 외모 특징을 프롬프트에 포함
- 예: "young woman with long brown hair, wearing knit sweater"

### 출력 형식

```json
{
  "prompt_ko": "한글 프롬프트 (검토용)",
  "prompt_en": "English prompt for image generation, style tags, mood descriptors"
}
```

---

## 은유적 표현 가이드

| 추상 개념 | 시각적 표현 |
|----------|------------|
| 성공 | 산 정상에 선 사람, 트로피를 든 손 |
| 실패 | 무너진 탑, 땅에 떨어진 물건 |
| 시간 부족 | 모래시계, 달리는 사람 |
| 돈/재정 | 동전 더미, 저금통, 지갑 |
| 성장 | 새싹, 나무, 계단 오르는 모습 |
| 하락/감소 | 떨어지는 잎, 빈 공간 |
| 스트레스 | 머리 감싸는 사람, 어두운 구름 |
| 행복 | 햇살, 꽃, 미소 짓는 얼굴 |
