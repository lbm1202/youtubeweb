# 스토리보드 생성

전체 스토리 아크를 분석하고, 시청자 몰입을 위한 씬 분할 + 이미지 프롬프트를 생성합니다.

**자막 ID 기반 씬 매핑:**
- Python이 SRT를 JSON으로 파싱하여 자막 ID 부여
- Claude는 자막 ID 범위로 씬 정의 (`subtitle_range: [1, 5]`)
- Python이 실제 타임스탬프를 자동 계산

---

## 실행 단계

### Step 1: SRT 파싱 (Python)

```bash
.venv/bin/python src/storyboard/parse_srt.py {output_dir}/subtitle.srt
```
→ `_intermediate/subtitles.json` 생성

### Step 2: 프롬프트 실행

아래 프롬프트의 `{{SUBTITLES_JSON}}`에 subtitles.json 내용을 채워서 실행합니다.

### Step 3: JSON 저장

JSON 응답을 `{output_dir}/_intermediate/storyboard.json`에 저장합니다.

### Step 4: 타임스탬프 매핑 (Python)

```bash
.venv/bin/python src/storyboard/map_timestamps.py {output_dir}
```
→ `storyboard.json`에 `start`, `end` 필드 추가

---

## 프롬프트

```
You will be creating a YouTube storyboard from subtitle data. The storyboard will divide the content into engaging scenes with image prompts suitable for Whisk image generation.

Here is information about the Bill character who will appear in each scene:

<bill_character>
The dollar bill character
</bill_character>

Here is the subtitle data in JSON format. Each subtitle has an ID, timestamps, and text:

<subtitles>
{{SUBTITLES_JSON}}
</subtitles>

Your task is to analyze this transcript and create a storyboard that groups subtitles into scenes with corresponding image prompts.

# Requirements for the Storyboard

**Scene Division:**
- Group subtitles by **meaning and narrative flow**, not by fixed time duration
- Each scene should represent a coherent narrative moment or topic
- **Scene length: 1-5 subtitles, approximately 4-6 seconds each** (keep scenes short for fast pacing)
- Create scene divisions that keep YouTube viewers engaged and wanting to continue watching
- Ensure each scene reflects the overall story arc, not just isolated moments

**Image Prompt Requirements:**
- **Style**: Every prompt must specify "Vintage cartoon illustration" style
- **Forbidden Elements**: Do NOT include split screens, text overlays, speech bubbles, or any text elements in the image
- **Description Quality**: Be concise yet detailed enough to create a vivid scene - avoid being too simplistic
- **Bill Character Integration**: Bill (the dollar bill character) MUST appear in EVERY scene as an observer/narrator positioned somewhere in the frame, watching the action unfold. His facial expression must dramatically reflect the emotion of that scene's situation
- **Story Coherence**: Each image prompt must align with the overall narrative, not just describe that single scene in isolation

# Instructions

First, analyze the subtitles systematically. In <analysis> tags, complete the following steps:

1. Read through all subtitles and identify the overall story arc and key narrative beats
2. List the major topic transitions or emotional shifts in the content
3. Group subtitles into logical scenes based on meaning (note subtitle ID ranges for each proposed scene)
4. For each proposed scene, note the emotional tone (e.g., tense, triumphant, mysterious, humorous)
5. Based on those emotional tones, draft what Bill's facial expression and body language should be in each scene
6. Plan how to maintain viewer engagement through strategic scene divisions
7. Verify that no subtitle is skipped and scenes cover the entire content without gaps

This analysis step is crucial for maintaining quality when working with longer content. It's OK for this section to be quite long. Take your time to understand the full narrative before creating individual scenes.

After your analysis, output the storyboard as a JSON object. Output ONLY the JSON, no other text after the analysis.

Use this exact structure:

```json
{
  "scenes": [
    {
      "id": 1,
      "subtitle_range": [1, 4],
      "description": "brief description of what happens in this scene",
      "prompt_en": "Whisk image prompt in vintage cartoon illustration style...",
      "status": "pending"
    }
  ]
}
```

**Important: subtitle_range format**
- `subtitle_range: [start_id, end_id]` (inclusive)
- Example: `[1, 4]` means subtitles 1, 2, 3, 4 are in this scene
- The first scene MUST start with subtitle ID 1
- Each subsequent scene MUST start where the previous one ended + 1
- The last scene MUST end with the last subtitle ID

# Example Output

```json
{
  "scenes": [
    {
      "id": 1,
      "subtitle_range": [1, 4],
      "description": "Introduction - imagining a factory dependent on one supplier",
      "prompt_en": "Vintage cartoon illustration: A worried factory owner stands in front of his large manufacturing plant, looking at shipping trucks arriving with supplies. Bill the dollar bill character observes from the corner of the frame with wide, curious eyes and an intrigued expression, his paper body slightly leaning forward with interest.",
      "status": "pending"
    },
    {
      "id": 2,
      "subtitle_range": [5, 8],
      "description": "The supplier suddenly cuts off supply, factory in crisis",
      "prompt_en": "Vintage cartoon illustration: A factory with smokestacks standing idle, conveyor belts stopped. Workers look worried outside the gates. A large 'NO ENTRY' sign on the supplier's warehouse in the background. Bill the dollar bill character peeks from behind machinery with a shocked, horrified expression, his edges curled in panic.",
      "status": "pending"
    }
  ]
}
```

# Critical Reminders

- Bill must appear in EVERY scene as an observer with expressions that match the scene's emotion
- No text, split screens, or speech bubbles allowed in any image prompt
- Use `subtitle_range` to specify which subtitles belong to each scene (NOT timestamps)
- Scenes must cover ALL subtitles with no gaps and no overlaps
- All prompts must specify "Vintage cartoon illustration" style
- Each image prompt must align with the overall narrative arc you identified in your analysis

Begin with your analysis of the subtitles, then output the JSON storyboard.
```

---

## 주의사항

### 자막 ID 연속성 검증

- 첫 씬은 반드시 자막 ID 1부터 시작
- 모든 자막이 빠짐없이 커버되어야 함
- 씬 간에 겹침이나 갭이 없어야 함

### 의미 단위 분할

- 시간이 아닌 **의미/내러티브**로 분할
- 주제 전환, 감정 변화, 스토리 비트 기준
- **1-5개 자막, 약 4-6초**가 한 씬 (빠른 템포 유지)

### 금지 요소

- text, letters, words, numbers
- split screen, speech bubbles
- charts, graphs
