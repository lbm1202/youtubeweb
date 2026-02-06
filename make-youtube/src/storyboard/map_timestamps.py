#!/usr/bin/env python3
"""
storyboard.json의 subtitle_range를 실제 타임스탬프로 변환

Usage:
    python src/storyboard/map_timestamps.py <output_dir>

Example:
    python src/storyboard/map_timestamps.py "output/꿀렁꿀렁 경제학/260201_일본_수출규제_역풍"

Input storyboard.json:
    {"id": 1, "subtitle_range": [1, 5], ...}

Output (in-place update):
    {"id": 1, "subtitle_range": [1, 5], "start": "00:00:00,000", "end": "00:00:07,733", ...}
"""

import argparse
import json
from pathlib import Path


def load_subtitles(subtitles_path: Path) -> dict[int, dict]:
    """자막 JSON을 로드하여 ID로 인덱싱된 딕셔너리 반환"""
    with open(subtitles_path, 'r', encoding='utf-8') as f:
        subtitles = json.load(f)

    return {s['id']: s for s in subtitles}


def map_timestamps(storyboard_path: Path, subtitles_path: Path) -> None:
    """
    storyboard.json의 subtitle_range를 실제 타임스탬프로 변환

    subtitle_range: [start_id, end_id] (inclusive)
    - start = subtitles[start_id].start
    - end = subtitles[end_id].end
    """
    # 자막 로드
    subtitle_map = load_subtitles(subtitles_path)

    # 스토리보드 로드
    with open(storyboard_path, 'r', encoding='utf-8') as f:
        storyboard = json.load(f)

    # 각 씬에 타임스탬프 매핑
    for scene in storyboard.get('scenes', []):
        subtitle_range = scene.get('subtitle_range')

        if not subtitle_range or len(subtitle_range) != 2:
            print(f"Warning: Scene {scene.get('id')} has invalid subtitle_range: {subtitle_range}")
            continue

        start_id, end_id = subtitle_range

        # 자막 ID 유효성 검사
        if start_id not in subtitle_map:
            print(f"Warning: Scene {scene.get('id')} references invalid start subtitle ID: {start_id}")
            continue
        if end_id not in subtitle_map:
            print(f"Warning: Scene {scene.get('id')} references invalid end subtitle ID: {end_id}")
            continue

        # 타임스탬프 매핑
        scene['start'] = subtitle_map[start_id]['start']
        scene['end'] = subtitle_map[end_id]['end']

    # 저장
    with open(storyboard_path, 'w', encoding='utf-8') as f:
        json.dump(storyboard, f, ensure_ascii=False, indent=2)

    print(f"Mapped timestamps for {len(storyboard.get('scenes', []))} scenes -> {storyboard_path}")


def main():
    parser = argparse.ArgumentParser(description='스토리보드에 타임스탬프 매핑')
    parser.add_argument('output_dir', help='출력 디렉토리 경로')

    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    storyboard_path = output_dir / '_intermediate' / 'storyboard.json'
    subtitles_path = output_dir / '_intermediate' / 'subtitles.json'

    # 파일 존재 확인
    if not storyboard_path.exists():
        print(f"Error: storyboard.json not found at {storyboard_path}")
        return 1

    if not subtitles_path.exists():
        print(f"Error: subtitles.json not found at {subtitles_path}")
        return 1

    map_timestamps(storyboard_path, subtitles_path)
    return 0


if __name__ == '__main__':
    exit(main())
