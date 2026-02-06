# Whisk 이미지 생성 가이드

Google Whisk (labs.google)를 이용한 이미지 생성 가이드입니다.

## 개요

Whisk은 Google Labs에서 제공하는 이미지 생성 도구입니다. Imagen 3 모델을 사용합니다.

## 쿠키 설정

### 쿠키 추출 방법

1. Chrome에서 https://labs.google 접속
2. Google 계정으로 로그인
3. 개발자 도구 열기 (F12)
4. Network 탭 선택
5. 아무 요청 클릭 → Headers → Cookie 값 복사

### whisk-cookies.json 설정

```json
{
  "accounts": [
    {
      "name": "main",
      "email": "your-email@gmail.com",
      "cookie": "복사한 쿠키 값..."
    },
    {
      "name": "sub1",
      "email": "sub-email@gmail.com",
      "cookie": "..."
    }
  ]
}
```

### 쿠키 만료

- 쿠키는 일정 시간 후 만료됩니다
- "쿠키 갱신 필요" 에러 발생 시 다시 추출
- 여러 계정을 등록해두면 백업 가능

## 프롬프트 작성 가이드

### 기본 구조

```
[피사체] + [동작/상태] + [환경/배경] + [스타일] + [분위기/조명]
```

### 예시

```
young woman reading book in cozy cafe, warm afternoon sunlight through window,
ghibli style illustration, soft pastel colors, peaceful atmosphere
```

### 효과적인 키워드

#### 스타일
- `ghibli style illustration` - 지브리 스타일
- `watercolor painting` - 수채화
- `digital art` - 디지털 아트
- `anime style` - 애니메이션
- `oil painting` - 유화
- `pencil sketch` - 연필 스케치

#### 조명/분위기
- `soft natural lighting` - 부드러운 자연광
- `golden hour` - 골든아워
- `warm atmosphere` - 따뜻한 분위기
- `dramatic lighting` - 극적인 조명
- `dreamy mood` - 몽환적인 분위기

#### 색감
- `soft pastel colors` - 파스텔톤
- `warm earth tones` - 어스톤
- `vibrant colors` - 선명한 색
- `muted colors` - 차분한 색
- `monochrome` - 단색

#### 구도
- `close-up shot` - 클로즈업
- `wide angle view` - 와이드 앵글
- `bird's eye view` - 부감
- `low angle shot` - 앙각
- `centered composition` - 중앙 구도

### 피해야 할 것

1. **텍스트 요청 금지**
   - ❌ `with text "Hello"`
   - ❌ `showing sign that says...`

2. **실사 요청 주의**
   - `photo realistic`는 품질이 들쭉날쭉

3. **복잡한 장면**
   - 한 이미지에 너무 많은 요소 X
   - 단순하고 명확한 주제

4. **특정 브랜드/저작권**
   - 실제 브랜드, 캐릭터 이름 X

## API 사용량 관리

### 제한사항
- 비공식 API이므로 명확한 제한 없음
- 너무 빠른 연속 요청 시 일시 차단 가능

### 권장 설정

config.yaml:
```yaml
whisk:
  max_concurrent: 3      # 동시 요청 수
  min_delay: 1.0         # 최소 딜레이 (초)
  max_delay: 3.0         # 최대 딜레이 (초)
  max_retries: 2         # 재시도 횟수
```

### 여러 계정 활용
- 계정 풀로 부하 분산
- 하나가 차단되어도 다른 계정 사용

## 정책 위반 대응

### 생성 거부되는 경우
- 폭력적/선정적 내용
- 실존 인물 묘사
- 저작권 침해 의심

### 대응 방법
1. 프롬프트 수정 (더 추상적으로)
2. 다른 표현 방법 시도
3. 해당 씬 스킵

## 이미지 품질 향상 팁

### 1. 구체적으로 작성
```
❌ woman in room
✅ young woman with long brown hair sitting by window in cozy bedroom, morning light
```

### 2. 스타일 명시
```
❌ cute cat
✅ cute cat, ghibli style illustration, soft colors, detailed fur
```

### 3. 분위기 키워드 추가
```
peaceful, warm, cozy, dreamy, nostalgic, cheerful
```

### 4. 배경 묘사
```
detailed background, scenic view, natural environment
```

## 문제 해결

### "Invalid cookie" 에러
→ 쿠키 재추출 필요

### 이미지가 흐릿함
→ `high quality, detailed, sharp` 키워드 추가

### 원하는 스타일이 안 나옴
→ 스타일 키워드를 프롬프트 앞쪽에 배치

### 캐릭터가 일관되지 않음
→ 외모 특징을 구체적으로 매번 명시
