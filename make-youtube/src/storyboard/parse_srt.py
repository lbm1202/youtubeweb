#!/usr/bin/env python3
"""
SRT 파일을 JSON으로 파싱하여 자막 목록 생성

Usage:
    python src/storyboard/parse_srt.py <srt_path> [-o <output_path>]

Example:
    python src/storyboard/parse_srt.py output/channel/project/subtitle.srt
    # -> output/channel/project/_intermediate/subtitles.json
"""

import argparse
import json
import re
from pathlib import Path


def parse_srt(srt_path: str) -> list[dict]:
    """
    SRT 파일을 파싱하여 자막 목록 반환

    Returns:
        [
            {"id": 1, "start": "00:00:00,000", "end": "00:00:01,967", "text": "여러분, 한번 상상해보세요."},
            {"id": 2, "start": "00:00:01,967", "end": "00:00:04,000", "text": "여러분이 공장을 운영하는데"},
            ...
        ]
    """
    path = Path(srt_path)

    # UTF-8 BOM 처리
    content = path.read_text(encoding='utf-8-sig')

    subtitles = []

    # SRT 블록 패턴: 번호, 타임스탬프, 텍스트
    pattern = re.compile(
        r'(\d+)\s*\n'  # 자막 번호
        r'(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})\s*\n'  # 타임스탬프
        r'(.+?)(?=\n\n|\n*$)',  # 텍스트 (다음 빈 줄 또는 파일 끝까지)
        re.DOTALL
    )

    for match in pattern.finditer(content):
        subtitle_id = int(match.group(1))
        start = match.group(2)
        end = match.group(3)
        text = match.group(4).strip().replace('\n', ' ')  # 여러 줄은 공백으로 연결

        subtitles.append({
            "id": subtitle_id,
            "start": start,
            "end": end,
            "text": text
        })

    return subtitles


def main():
    parser = argparse.ArgumentParser(description='SRT 파일을 JSON으로 파싱')
    parser.add_argument('srt_path', help='SRT 파일 경로')
    parser.add_argument('-o', '--output', help='출력 JSON 경로 (기본: _intermediate/subtitles.json)')

    args = parser.parse_args()

    srt_path = Path(args.srt_path)

    # 출력 경로 결정
    if args.output:
        output_path = Path(args.output)
    else:
        # subtitle.srt가 있는 폴더의 _intermediate/subtitles.json
        if srt_path.parent.name == '_intermediate':
            output_path = srt_path.parent / 'subtitles.json'
        else:
            output_path = srt_path.parent / '_intermediate' / 'subtitles.json'

    # 출력 디렉토리 생성
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # 파싱 및 저장
    subtitles = parse_srt(args.srt_path)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(subtitles, f, ensure_ascii=False, indent=2)

    print(f"Parsed {len(subtitles)} subtitles -> {output_path}")


if __name__ == '__main__':
    main()
