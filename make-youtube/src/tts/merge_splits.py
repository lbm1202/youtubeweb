#!/usr/bin/env python3
"""
분할 결과 병합기

Subagent가 생성한 split_part_*.json 파일들을 하나의 split.json으로 병합합니다.
"""

import argparse
import json
from pathlib import Path


def merge_splits(
    chunks_dir: str | Path,
    output_path: str | Path
) -> list:
    """
    split_part_*.json 파일들을 병합합니다.

    Args:
        chunks_dir: 청크 파일이 있는 디렉토리
        output_path: 출력 파일 경로 (split.json)

    Returns:
        병합된 결과 리스트
    """
    chunks_dir = Path(chunks_dir)
    output_path = Path(output_path)

    # split_part_*.json 파일 찾기
    part_files = sorted(chunks_dir.glob("split_part_*.json"))

    if not part_files:
        print("⚠️ 병합할 파일이 없습니다.")
        # 빈 배열 저장
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump([], f)
        return []

    print(f"📦 {len(part_files)}개 파일 병합")

    # 모든 파트 읽기
    merged = []
    for part_file in part_files:
        print(f"  읽는 중: {part_file.name}")
        with open(part_file, "r", encoding="utf-8") as f:
            part_data = json.load(f)

        # 다양한 형식 허용
        if isinstance(part_data, dict) and "results" in part_data:
            items = part_data["results"]
        elif isinstance(part_data, list):
            items = part_data
        else:
            print(f"  ⚠️ {part_file.name}: 예상치 못한 형식, 스킵")
            continue

        # 키 이름 정규화 (sentence_id → sentence_idx)
        for item in items:
            if "sentence_id" in item and "sentence_idx" not in item:
                item["sentence_idx"] = item.pop("sentence_id")
            merged.append(item)

    # sentence_idx 기준 정렬
    merged.sort(key=lambda x: x.get("sentence_idx", 0))

    # 결과 저장
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)

    print(f"✓ 병합 완료: {output_path} ({len(merged)}개 문장)")

    return merged


def main():
    parser = argparse.ArgumentParser(description="분할 결과 병합기")
    parser.add_argument("chunks_dir", help="청크 디렉토리 경로 (_intermediate/chunks)")
    parser.add_argument("-o", "--output", required=True, help="출력 파일 경로 (split.json)")

    args = parser.parse_args()

    merge_splits(args.chunks_dir, args.output)


if __name__ == "__main__":
    main()
