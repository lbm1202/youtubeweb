#!/usr/bin/env python3
"""Test subject (character) image generation with Whisk API."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from whisk_api.client import Whisk
from whisk_api.constants import ImageAspectRatio


async def test_subject_generation(
    subject_image_path: str,
    prompt: str,
    cookies_path: str,
    output_path: str,
):
    """Test generating an image with a subject reference."""

    # Load cookies (환경변수 우선, 없으면 파일)
    import os
    whisk_env = os.getenv('WHISK_COOKIES')
    if whisk_env:
        cookies_data = json.loads(whisk_env)
    else:
        with open(cookies_path, 'r', encoding='utf-8') as f:
            cookies_data = json.load(f)

    cookie = cookies_data['accounts'][0]['cookie']
    print(f"계정: {cookies_data['accounts'][0].get('name', cookies_data['accounts'][0].get('email', '?'))}")

    # Initialize Whisk client
    whisk = Whisk(cookie)

    # Create project
    project = await whisk.new_project("Subject Test")
    print(f"프로젝트 생성: {project.project_id}")

    # Step 1: Generate caption for subject image
    print(f"\n[1/3] 캡션 생성 중... ({subject_image_path})")
    caption = await project.caption_image(subject_image_path)
    print(f"캡션 (len={len(caption)}): {caption[:200] if caption else 'EMPTY'}...")

    # Step 2: Upload subject image
    print(f"\n[2/3] Subject 이미지 업로드 중...")
    subject = await project.upload_subject(subject_image_path, caption)
    print(f"Subject ID (len={len(subject.media_generation_id)}): {subject.media_generation_id[:80] if subject.media_generation_id else 'EMPTY'}...")

    # Step 3: Generate image with subject
    print(f"\n[3/3] 이미지 생성 중...")
    print(f"프롬프트: {prompt[:80]}...")

    media = await project.generate_with_subject(
        prompt=prompt,
        subject=subject,
        aspect_ratio=ImageAspectRatio.LANDSCAPE,
    )

    # Save image
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    saved_path = media.save(output_file.parent)
    saved_path.rename(output_file)

    print(f"\n✓ 완료! 저장됨: {output_file}")


def main():
    parser = argparse.ArgumentParser(description='Test subject image generation')
    parser.add_argument('subject_image', help='Path to subject (character) image')
    parser.add_argument('--prompt', '-p',
                       default='A character standing in front of a busy city street, waving hello',
                       help='Prompt for image generation')
    parser.add_argument('--cookies', '-c', default='whisk-cookies.json',
                       help='Path to Whisk cookies file')
    parser.add_argument('--output', '-o', default='test_output.png',
                       help='Output image path')

    args = parser.parse_args()

    asyncio.run(test_subject_generation(
        subject_image_path=args.subject_image,
        prompt=args.prompt,
        cookies_path=args.cookies,
        output_path=args.output,
    ))


if __name__ == '__main__':
    main()
