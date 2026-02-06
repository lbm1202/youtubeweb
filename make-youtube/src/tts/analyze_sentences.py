#!/usr/bin/env python3
"""
alignment.json에서 문장을 추출하고 분할 필요 여부를 판별합니다.

출력: sentences.json
- settings: {max_chars}
- sentences: [{idx, text, chars, needs_split, words}, ...]
"""

import argparse
import json
from pathlib import Path


def extract_words_with_timing(alignment: dict) -> list[dict]:
    """
    alignment 데이터에서 단어별 타이밍을 추출합니다.

    Returns:
        [{"word": "작년", "start": 0.0, "end": 0.32}, ...]
    """
    characters = alignment.get("characters", [])
    start_times = alignment.get("character_start_times_seconds", [])
    end_times = alignment.get("character_end_times_seconds", [])

    words = []
    current_word = ""
    word_start = None
    word_end = None

    for i, char in enumerate(characters):
        if char == " " or char == "\n":
            if current_word:
                words.append({
                    "word": current_word,
                    "start": word_start,
                    "end": word_end
                })
                current_word = ""
                word_start = None
        else:
            if word_start is None:
                word_start = start_times[i]
            current_word += char
            word_end = end_times[i]

    # 마지막 단어 추가
    if current_word:
        words.append({
            "word": current_word,
            "start": word_start,
            "end": word_end
        })

    return words


def group_into_sentences(words: list[dict]) -> list[dict]:
    """
    단어들을 문장 단위로 그룹화합니다.
    따옴표 안의 내용은 마침표가 있어도 하나의 문장으로 유지합니다.

    Returns:
        [{
            "text": "작년 한 해 대한민국에서...",
            "start": 0.0,
            "end": 3.5,
            "words": [...]
        }, ...]
    """
    sentences = []
    current_words = []
    sentence_end_marks = ('.', '?', '!')

    in_quote = False  # 따옴표 안에 있는지 추적

    for word in words:
        current_words.append(word)
        word_text = word["word"].rstrip()

        # 따옴표 상태 토글 (홀수 개면 토글, 짝수 개면 유지)
        if '"' in word_text:
            if word_text.count('"') % 2 == 1:
                in_quote = not in_quote

        # 문장 끝 체크: 따옴표 밖에서만 분리
        if word_text[-1:] in sentence_end_marks and not in_quote:
            text = " ".join(w["word"] for w in current_words)
            sentences.append({
                "text": text,
                "start": current_words[0]["start"],
                "end": current_words[-1]["end"],
                "words": current_words.copy()
            })
            current_words = []

    # 남은 단어들 처리
    if current_words:
        sentences.append({
            "text": " ".join(w["word"] for w in current_words),
            "start": current_words[0]["start"],
            "end": current_words[-1]["end"],
            "words": current_words.copy()
        })

    return sentences


def count_chars_without_spaces(text: str) -> int:
    """공백 제외 글자 수"""
    return len(text.replace(" ", ""))


def analyze_sentences(
    alignment: dict,
    max_chars: int = 25
) -> dict:
    """
    alignment에서 문장을 추출하고 분할 필요 여부를 판별합니다.

    Returns:
        {
            "settings": {"max_chars": 25},
            "sentences": [...]
        }
    """
    # 1. 단어별 타이밍 추출
    words = extract_words_with_timing(alignment)
    print(f"단어 수: {len(words)}개")

    # 2. 문장 단위로 그룹화
    sentences = group_into_sentences(words)
    print(f"문장 수: {len(sentences)}개")

    # 3. 분할 필요 여부 판별
    result_sentences = []
    needs_split_count = 0

    for idx, sentence in enumerate(sentences):
        chars = count_chars_without_spaces(sentence["text"])
        needs_split = chars > max_chars

        if needs_split:
            needs_split_count += 1

        result_sentences.append({
            "idx": idx,
            "text": sentence["text"],
            "chars": chars,
            "needs_split": needs_split,
            "words": sentence["words"]
        })

    print(f"분할 필요: {needs_split_count}개 (max_chars={max_chars})")

    return {
        "settings": {
            "max_chars": max_chars
        },
        "sentences": result_sentences
    }


def main():
    parser = argparse.ArgumentParser(description="alignment.json에서 문장 분석")
    parser.add_argument("alignment_path", help="alignment.json 파일 경로")
    parser.add_argument("-o", "--output", required=True, help="출력 파일 경로 (sentences.json)")
    parser.add_argument("--config", help="설정 파일 경로 (settings.json)")
    parser.add_argument("--max-chars", type=int, default=25, help="최대 글자 수 (기본값: 25)")

    args = parser.parse_args()

    # alignment 로드
    with open(args.alignment_path, "r", encoding="utf-8") as f:
        alignment = json.load(f)

    # config에서 설정 로드 (있으면)
    max_chars = args.max_chars

    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            config = json.load(f)
            subtitle_config = config.get("subtitle", {})
            max_chars = subtitle_config.get("max_chars", max_chars)

    # 분석 실행
    result = analyze_sentences(alignment, max_chars)

    # 결과 저장
    output_path = Path(args.output)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {output_path}")

    # 분할 필요한 문장만 별도 저장 (Claude용, words 제외)
    to_split = [
        {"idx": s["idx"], "text": s["text"], "chars": s["chars"]}
        for s in result["sentences"]
        if s["needs_split"]
    ]

    if to_split:
        to_split_output = {
            "settings": result["settings"],
            "sentences": to_split
        }
        to_split_path = output_path.parent / "sentences_to_split.json"
        with open(to_split_path, "w", encoding="utf-8") as f:
            json.dump(to_split_output, f, ensure_ascii=False, indent=2)
        print(f"✓ 분할 필요: {to_split_path} ({len(to_split)}개)")


if __name__ == "__main__":
    main()
