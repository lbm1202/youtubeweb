# 이미지 재생성 상세 가이드

특정 씬의 이미지만 재생성할 때 참고합니다.

## 사용 예시

```
"씬 3, 5, 7 이미지 다시 만들어줘"
"실패한 이미지만 재생성해줘"
"점수 낮은 이미지 재생성해줘"
"모든 이미지 다시 만들어줘"
"씬 3 이미지가 너무 어두워요. 더 밝게 해주세요"
```

## 재생성 옵션

| 옵션 | 설명 |
|------|------|
| 특정 씬 | "씬 3, 5, 7 재생성" |
| --failed | 실패한 씬만 재생성 |
| --below-threshold | 점수 미달 씬만 재생성 |
| --all | 모든 씬 재생성 |
| --keep-original | 원본 유지하고 새 버전 추가 |
| --variations N | 같은 프롬프트로 N개 변형 생성 |

## 워크플로우

### 1. storyboard.json 로드
- 기존 스토리보드 데이터 확인
- 대상 씬 필터링

### 2. 프롬프트 확인/수정
재생성 전 프롬프트 검토:
```
씬 3: "young woman in cafe..."

현재 프롬프트를 사용할까요?
1. 그대로 사용
2. 프롬프트 수정
3. 새로 생성
```

### 3. 이미지 생성
- Whisk API로 새 이미지 생성
- 기존 이미지는 `images/backup/`으로 이동

### 4. 검증 (선택)
- 새 이미지 검증
- 점수 업데이트

### 5. 저장
- storyboard.json 업데이트
- storyboard.html 재생성

## 프롬프트 수정 방법

### 자연어로 수정 요청
```
"씬 3의 이미지가 너무 어두워요. 더 밝고 따뜻하게 해주세요."
```

Claude가 프롬프트를 수정:
```
기존: "woman in dark cafe, moody lighting..."
수정: "woman in bright cafe, warm golden sunlight, cheerful atmosphere..."
```

### 직접 프롬프트 지정
```
"씬 3을 이 프롬프트로 재생성해줘: young woman smiling in sunny cafe..."
```

## --keep-original 옵션

원본 이미지 유지하고 새 이미지 추가 생성:
```
images/
├── scene_003.png          # 원본
└── scene_003_v2.png       # 새 버전
```

## --variations 옵션

같은 프롬프트로 N개의 변형 생성:
```
"씬 3 변형 3개 만들어줘"
```

결과:
```
images/
├── scene_003_var1.png
├── scene_003_var2.png
└── scene_003_var3.png
```

## storyboard.json 업데이트

재생성 후 업데이트되는 필드:
```json
{
  "id": 3,
  "image_path": "images/scene_003.png",
  "image_status": "completed",
  "validation_score": 8,
  "regeneration_count": 1,
  "prompt_history": [
    {
      "prompt_en": "이전 프롬프트...",
      "timestamp": "2024-01-26 12:00"
    }
  ]
}
```

## 진행 상황 표시

```
=== 이미지 재생성 ===

대상 씬: 3, 5, 7 (총 3개)

[1/3] 씬 3
  프롬프트: young woman in cafe...
  생성 중... ✓ 완료 (점수: 8)

[2/3] 씬 5
  프롬프트: city street at night...
  생성 중... ✓ 완료 (점수: 7)

[3/3] 씬 7
  프롬프트: cozy bedroom...
  생성 중... ✓ 완료 (점수: 9)

=== 완료 ===
- 성공: 3/3
- 평균 점수: 8.0
```

## 에러 처리

- **Whisk 쿠키 만료**: 쿠키 갱신 안내
- **정책 위반**: 프롬프트 수정 제안
- **반복 실패**: 수동 검토 권장

## 뷰어와 연동

storyboard.html에서:
1. 마음에 안 드는 이미지 클릭
2. "재생성" 버튼
3. 프롬프트 수정 또는 그대로 재생성
4. Claude Code에서 자동으로 재생성 실행
