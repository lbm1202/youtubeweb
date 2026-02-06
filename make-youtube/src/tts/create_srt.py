#!/usr/bin/env python3
"""
sentences.json 기반 SRT 생성기

sentences.json의 문장과 단어별 타이밍을 사용하여 정확한 자막을 생성합니다.
문장 분할 정보는 외부(Claude)에서 split.json으로 전달받습니다.
"""

import argparse
import json
from pathlib import Path


def format_srt_time(seconds: float) -> str:
    """초를 SRT 시간 형식으로 변환 (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def map_timing_to_parts(parts: list[str], words: list[dict]) -> list[dict]:
    """
    분할된 텍스트 파트에 단어 기반 정확한 타이밍을 매핑합니다.

    Args:
        parts: ["작년 한 해", "대한민국에서", ...]
        words: [{"word": "작년", "start": 0.0, "end": 0.32}, ...]

    Returns:
        [{"text": "작년 한 해", "start": 0.0, "end": 0.96}, ...]
    """
    result = []
    word_index = 0

    for part in parts:
        part_clean = part.replace(" ", "")
        part_start = None
        part_end = None
        matched_chars = 0

        while word_index < len(words) and matched_chars < len(part_clean):
            word = words[word_index]
            word_clean = word["word"].replace(" ", "")

            if part_start is None:
                part_start = word["start"]

            part_end = word["end"]
            matched_chars += len(word_clean)
            word_index += 1

        if part_start is not None:
            result.append({
                "text": part,
                "start": part_start,
                "end": part_end
            })

    return result


def get_conversions_for_sentence(tts_map: dict, sentence_idx: int) -> list[dict]:
    """
    특정 문장에 해당하는 tts 변환 목록을 반환합니다.

    Args:
        tts_map: {"mappings": [{"original_sentence": "...", "conversions": [...]}]}
        sentence_idx: 문장 인덱스

    Returns:
        해당 문장의 conversion 리스트 (긴 reading 순으로 정렬됨)
    """
    result = []
    for mapping in tts_map.get("mappings", []):
        for conv in mapping.get("conversions", []):
            if conv.get("sentence_idx") == sentence_idx:
                result.append(conv)
    # 긴 것부터 치환 (예: "사십 퍼센트대에서"를 "사십"보다 먼저)
    return sorted(result, key=lambda x: -len(x.get("reading", "")))


def replace_reading_to_original(text: str, conversions: list[dict]) -> str:
    """
    TTS용 읽기 텍스트를 원본으로 역변환합니다.
    예: "사십 퍼센트대에서" → "40%대에서"

    Args:
        text: 변환할 텍스트
        conversions: [{"reading": "사십 퍼센트대에서", "original": "40%대에서"}, ...]
    """
    if not conversions:
        return text

    result = text
    for conv in conversions:
        reading = conv.get("reading", "")
        original = conv.get("original", "")
        if reading and original:
            result = result.replace(reading, original)
    return result


# 하위 호환성을 위해 기존 함수 유지 (deprecated)
def get_mappings_for_sentence(mappings: list[dict], sentence_idx: int) -> list[dict]:
    """
    [DEPRECATED] get_conversions_for_sentence 사용 권장

    특정 문장에 해당하는 숫자 매핑만 반환합니다.
    기존 number_map 형식 호환용.
    """
    result = [m for m in mappings if m.get("sentence_idx") == sentence_idx]
    return sorted(result, key=lambda x: -len(x.get("korean", "")))


def replace_korean_numbers(text: str, mappings: list[dict]) -> str:
    """
    [DEPRECATED] replace_reading_to_original 사용 권장

    한글 숫자를 아라비아 숫자로 치환합니다.
    기존 number_map 형식 호환용.
    """
    if not mappings:
        return text

    result = text
    for m in mappings:
        korean = m.get("korean", "")
        arabic = m.get("arabic", "")
        if korean and arabic:
            result = result.replace(korean, arabic)
    return result


def create_srt(
    sentences: list[dict],
    output_path: str | Path,
    split_data: list[dict] | None = None,
    tts_map: dict | None = None,
    number_map: list[dict] | None = None  # deprecated, 하위 호환용
) -> list[dict]:
    """
    sentences 데이터에서 SRT 파일을 생성합니다.

    Args:
        sentences: analyze_sentences.py 출력의 sentences 배열
        output_path: 출력 SRT 파일 경로
        split_data: 문장 분할 데이터 [{"sentence_idx": 0, "parts": ["분할1", "분할2"]}, ...]
                    None이면 문장 단위로만 자막 생성
        tts_map: TTS 변환 매핑 {"mappings": [{"conversions": [...]}]}
        number_map: [DEPRECATED] 기존 숫자 매핑 리스트

    Returns:
        생성된 자막 리스트
    """
    print(f"문장 수: {len(sentences)}개")

    # 1. 분할 데이터 적용 (sentence_idx 추적)
    subtitles = []

    if split_data:
        # split_data를 sentence_idx로 인덱싱
        split_map = {item["sentence_idx"]: item["parts"] for item in split_data}
        print(f"분할 적용: {len(split_map)}개 문장")

        for sentence in sentences:
            idx = sentence["idx"]
            if idx in split_map:
                # 분할된 파트 적용
                parts = split_map[idx]
                timed_parts = map_timing_to_parts(parts, sentence["words"])
                # 각 파트에 sentence_idx 추가
                for part in timed_parts:
                    part["sentence_idx"] = idx
                subtitles.extend(timed_parts)
            else:
                # 분할 없이 원본 사용
                subtitles.append({
                    "text": sentence["text"],
                    "start": sentence["words"][0]["start"],
                    "end": sentence["words"][-1]["end"],
                    "sentence_idx": idx
                })
    else:
        # split_data 없으면 문장 단위로
        for sentence in sentences:
            subtitles.append({
                "text": sentence["text"],
                "start": sentence["words"][0]["start"],
                "end": sentence["words"][-1]["end"],
                "sentence_idx": sentence["idx"]
            })

    # 2. TTS 역변환 (sentence_idx 기반)
    if tts_map:
        total_conversions = sum(
            len(m.get("conversions", [])) for m in tts_map.get("mappings", [])
        )
        print(f"TTS 역변환 중... ({total_conversions}개 변환)")
        for sub in subtitles:
            conversions = get_conversions_for_sentence(tts_map, sub["sentence_idx"])
            sub["text"] = replace_reading_to_original(sub["text"], conversions)
    elif number_map:
        # 하위 호환: 기존 number_map 형식
        print(f"[DEPRECATED] 숫자 역변환 중... ({len(number_map)}개 매핑)")
        for sub in subtitles:
            mappings = get_mappings_for_sentence(number_map, sub["sentence_idx"])
            sub["text"] = replace_korean_numbers(sub["text"], mappings)

    # 3. 자막 간격 없애기 (이전 자막 끝 = 다음 자막 시작)
    for i in range(len(subtitles) - 1):
        subtitles[i]["end"] = subtitles[i + 1]["start"]

    # 4. SRT 파일 작성 (UTF-8 BOM + CRLF for CapCut)
    output_path = Path(output_path)
    with open(output_path, "w", encoding="utf-8-sig", newline="\r\n") as f:
        for i, sub in enumerate(subtitles, 1):
            f.write(f"{i}\n")
            f.write(f"{format_srt_time(sub['start'])} --> {format_srt_time(sub['end'])}\n")
            f.write(f"{sub['text']}\n\n")

    print(f"✓ SRT 저장: {output_path} ({len(subtitles)}개 자막)")
    return subtitles


def main():
    parser = argparse.ArgumentParser(description="sentences.json 기반 SRT 생성기")
    parser.add_argument("sentences_path", help="sentences.json 파일 경로")
    parser.add_argument("-o", "--output", required=True, help="출력 SRT 파일 경로")
    parser.add_argument("--split-data", help="문장 분할 JSON 파일 경로")
    parser.add_argument("--tts-map", help="TTS 변환 매핑 JSON 파일 경로 (새 형식)")
    parser.add_argument("--number-map", help="[DEPRECATED] 숫자 매핑 JSON 파일 경로 (기존 형식)")

    args = parser.parse_args()

    # sentences 로드
    with open(args.sentences_path, "r", encoding="utf-8") as f:
        data = json.load(f)
        sentences = data["sentences"]

    # split_data 로드
    split_data = None
    if args.split_data:
        with open(args.split_data, "r", encoding="utf-8") as f:
            split_data = json.load(f)

    # tts_map 로드 (새 형식)
    tts_map = None
    if args.tts_map:
        with open(args.tts_map, "r", encoding="utf-8") as f:
            tts_map = json.load(f)
        if "mappings" not in tts_map:
            print("⚠️ tts_map에 'mappings' 키가 없습니다. TTS 역변환을 건너뜁니다.")
            tts_map = None

    # number_map 로드 (기존 형식, deprecated)
    number_map = None
    if args.number_map and not tts_map:  # tts_map이 있으면 무시
        print("⚠️ --number-map은 deprecated입니다. --tts-map 사용을 권장합니다.")
        with open(args.number_map, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "mappings" in data:
                number_map = data["mappings"]
            elif isinstance(data, list):
                number_map = data
            else:
                print("⚠️ 기존 number_map 형식을 인식할 수 없습니다. 숫자 역변환을 건너뜁니다.")
                number_map = None

    create_srt(sentences, args.output, split_data, tts_map, number_map)


if __name__ == "__main__":
    main()
