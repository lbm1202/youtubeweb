#!/usr/bin/env python3
"""
대본에서 TTS 변환이 필요한 문장을 추출합니다.

script.txt를 읽고 숫자나 영어가 포함된 문장을 찾아
tts_map.json 초안을 생성합니다.
Claude가 이 파일을 보고 conversions 배열을 채웁니다.
"""

import argparse
import json
import re
from pathlib import Path


def needs_conversion(text: str) -> bool:
    """텍스트에 TTS 변환이 필요한 요소가 있는지 확인 (숫자 또는 영어)"""
    # 숫자 포함
    if re.search(r'\d', text):
        return True
    # 영어 포함 (SK, TV, IMF 등)
    if re.search(r'[a-zA-Z]', text):
        return True
    return False


def extract_tts_targets(script_path: str | Path) -> list[dict]:
    """
    대본에서 TTS 변환이 필요한 문장을 추출합니다.

    Args:
        script_path: script.txt 경로

    Returns:
        [{"original_sentence": "...", "conversions": []}, ...]
    """
    with open(script_path, "r", encoding="utf-8") as f:
        text = f.read()

    # 타임코드 라인 제거 (예: [0:00-0:30] ...)
    text = re.sub(r'\[\d+:\d+-\d+:\d+\].*?\n', '\n', text)
    # 구분선 제거
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    # 섹션 제목 제거 (예: "1막: 화려한 시작")
    text = re.sub(r'^\d+막:.*$', '', text, flags=re.MULTILINE)
    # 제목 라인 제거 (첫 줄)
    lines = text.strip().split('\n')
    if lines:
        text = '\n'.join(lines[1:])

    # 문장 단위로 나누기 (마침표/물음표/느낌표 기준)
    # 구두점을 유지하면서 split
    sentences = re.split(r'(?<=[.?!])\s+', text)

    results = []
    seen = set()  # 중복 방지

    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue

        if not needs_conversion(sentence):
            continue

        # 중복 체크
        if sentence in seen:
            continue
        seen.add(sentence)

        results.append({
            "original_sentence": sentence,
            "conversions": []  # Claude가 채울 부분
        })

    return results


def main():
    parser = argparse.ArgumentParser(description="대본에서 TTS 변환 대상 문장 추출")
    parser.add_argument("script_path", help="script.txt 경로")
    parser.add_argument("-o", "--output", help="출력 JSON 경로")

    args = parser.parse_args()

    results = extract_tts_targets(args.script_path)

    output = {"mappings": results}

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        print(f"✓ 저장: {args.output} ({len(results)}개 문장)")
    else:
        print(json.dumps(output, ensure_ascii=False, indent=2))

    print(f"\n총 {len(results)}개 문장 추출됨")


if __name__ == "__main__":
    main()
