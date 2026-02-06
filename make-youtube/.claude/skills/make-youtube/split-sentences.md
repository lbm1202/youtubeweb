# 문장 분할

긴 문장들을 자막에 적합하게 분할합니다.

**입력**: `_intermediate/sentences_to_split.json`
**출력**: `_intermediate/split.json`

---

## Subagent 호출

`chunk_manifest.json` 읽고 chunk_count만큼 Subagent 병렬 호출.
- chunk_count가 0이면 스킵

### chunk_manifest.json 예시

```json
{
  "chunk_count": 3,
  "settings": {"max_chars": 27},
  "files": ["chunk_001.json", "chunk_002.json", "chunk_003.json"]
}
```

### Task tool 병렬 호출

chunk_count만큼 **동시에** Task tool 호출:

```
Task tool 호출 (chunk_count개 동시):
- subagent_type: "general-purpose"
- model: "opus"
- prompt: 아래 템플릿
```

### 프롬프트 템플릿

Task 호출 전:
1. `{channel}` = output_dir 경로에서 추출 (예: `output/꿀렁꿀렁 경제학/250130_1200_제목/` → `꿀렁꿀렁 경제학`)
2. `channels/{channel}/split-prompt.md` 읽어서 `{split_prompt_content}`에 삽입

```
{output_dir}/_intermediate/chunks/chunk_00N.json 파일을 읽고 문장을 분할해주세요.
max_chars 이하로 (공백 제외).

## 채널별 분할 규칙
{split_prompt_content}

## 출력 형식 (정확히 따를 것!)

파일: {output_dir}/_intermediate/chunks/split_part_00N.json

최상위는 반드시 배열 [] (객체 {} 아님!):

[
  {"sentence_idx": 0, "parts": ["파트1", "파트2"]},
  {"sentence_idx": 1, "parts": ["분할 불필요한 원문 그대로"]}
]

절대 규칙:
- 최상위는 배열 []
- 키는 sentence_idx (sentence_id 아님!)
- parts만 포함 (original, char_count 등 추가 필드 금지)
- JSON만 파일에 저장, 설명 텍스트 없음
```
