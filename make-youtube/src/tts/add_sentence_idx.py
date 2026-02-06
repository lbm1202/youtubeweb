#!/usr/bin/env python3
"""
tts_map.json에 sentence_idx를 추가합니다.

sentences.json에서 reading_context를 검색하여
해당 문장의 idx를 찾아 각 conversion에 추가합니다.

새 구조:
{
  "mappings": [
    {
      "original_sentence": "의존도가 40%대에서 7%대로 곤두박질쳤어요.",
      "conversions": [
        {
          "original": "40%대에서",
          "reading": "사십 퍼센트대에서",
          "reading_context": "의존도가 사십 퍼센트대에서 칠 퍼센트대로",
          "sentence_idx": 0  // 추가됨
        }
      ]
    }
  ]
}
"""

import argparse
import json
from pathlib import Path


def find_sentence_idx(sentences: list[dict], reading_context: str) -> int | None:
    """
    sentences에서 reading_context가 포함된 문장의 idx를 찾습니다.
    공백을 제외하고 매칭합니다 (TTS alignment 띄어쓰기 차이 대응).

    Args:
        sentences: [{"idx": 0, "text": "...", ...}, ...]
        reading_context: 검색할 컨텍스트 문자열

    Returns:
        찾은 문장의 idx, 없으면 None
    """
    context_clean = reading_context.replace(" ", "")
    for sentence in sentences:
        text_clean = sentence["text"].replace(" ", "")
        if context_clean in text_clean:
            return sentence["idx"]
    return None


def add_sentence_idx(tts_map: dict, sentences: list[dict]) -> dict:
    """
    tts_map의 각 conversion에 sentence_idx를 추가합니다.

    Args:
        tts_map: {"mappings": [{"original_sentence": "...", "conversions": [...]}]}
        sentences: sentences.json의 sentences 배열

    Returns:
        sentence_idx가 추가된 tts_map
    """
    mappings = tts_map.get("mappings", [])

    for mapping in mappings:
        conversions = mapping.get("conversions", [])
        for conv in conversions:
            reading_context = conv.get("reading_context", "")
            if reading_context:
                idx = find_sentence_idx(sentences, reading_context)
                if idx is not None:
                    conv["sentence_idx"] = idx
                    print(f"  ✓ '{conv['reading']}' → sentence_idx: {idx}")
                else:
                    print(
                        f"  ⚠️ '{conv['reading']}' 컨텍스트를 찾을 수 없음: '{reading_context}'"
                    )
            else:
                print(f"  ⚠️ '{conv['reading']}' reading_context 없음")

    return tts_map


def main():
    parser = argparse.ArgumentParser(description="tts_map.json에 sentence_idx 추가")
    parser.add_argument("tts_map_path", help="tts_map.json 파일 경로")
    parser.add_argument("sentences_path", help="sentences.json 파일 경로")
    parser.add_argument("-o", "--output", help="출력 파일 경로 (기본: 덮어쓰기)")

    args = parser.parse_args()

    # tts_map 로드
    with open(args.tts_map_path, "r", encoding="utf-8") as f:
        tts_map = json.load(f)

    # sentences 로드
    with open(args.sentences_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        sentences = data["sentences"]

    # conversion 개수 계산
    total_conversions = sum(
        len(m.get("conversions", [])) for m in tts_map.get("mappings", [])
    )
    print(f"매핑 수: {len(tts_map.get('mappings', []))}개 문장, {total_conversions}개 변환")

    # sentence_idx 추가
    result = add_sentence_idx(tts_map, sentences)

    # 저장
    output_path = Path(args.output) if args.output else Path(args.tts_map_path)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"✓ 저장: {output_path}")


if __name__ == "__main__":
    main()
