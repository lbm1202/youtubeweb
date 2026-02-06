#!/usr/bin/env python3
"""Generate images for storyboard using Whisk API."""

import argparse
import asyncio
import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

# Add parent to path for whisk-api package import
sys.path.insert(0, str(Path(__file__).parent))

from whisk_api.client import Whisk
from whisk_api.constants import ImageAspectRatio
from whisk_api.project import SubjectConfig, Project


@dataclass
class AccountState:
    """계정 상태 관리"""
    name: str
    cookie: str
    client: Whisk | None = None
    project: Project | None = None
    subject: SubjectConfig | None = None
    request_count: int = 0
    active_requests: int = 0  # 현재 진행 중인 요청 수
    is_available: bool = True


def find_channel_character(storyboard_path: str) -> Path | None:
    """Find character image from channel directory based on storyboard path.

    Expected path structure:
    output/{channel}/{project}/_intermediate/storyboard.json
    channels/{channel}/characters/*.png
    """
    storyboard_dir = Path(storyboard_path).parent

    # Navigate up to find channel name
    if storyboard_dir.name == "_intermediate":
        project_dir = storyboard_dir.parent
        channel_name = project_dir.parent.name
    else:
        channel_name = storyboard_dir.parent.name

    # Look for character images in channel directory
    channel_characters_dir = Path(__file__).parent.parent.parent / "channels" / channel_name / "characters"

    if channel_characters_dir.exists():
        # Find first PNG image
        for img_file in channel_characters_dir.glob("*.png"):
            return img_file
        for img_file in channel_characters_dir.glob("*.jpg"):
            return img_file

    return None


class AccountPool:
    """여러 계정을 관리하고 병렬로 이미지를 생성"""

    def __init__(self, accounts_data: list[dict], max_per_account: int = 3):
        self.accounts: list[AccountState] = [
            AccountState(
                name=acc.get('name', acc.get('email', f'account_{i}')),
                cookie=acc['cookie'],
            )
            for i, acc in enumerate(accounts_data)
        ]
        self.max_per_account = max_per_account  # 계정당 최대 동시 요청
        self._lock = asyncio.Lock()
        self._account_available = asyncio.Condition(self._lock)

    async def _get_next_account(self) -> AccountState:
        """사용 가능한 계정 반환 (계정당 max_per_account 제한)"""
        async with self._account_available:
            while True:
                # 사용 가능하고 여유 있는 계정 찾기
                available = [
                    a for a in self.accounts
                    if a.is_available and a.active_requests < self.max_per_account
                ]
                if available:
                    # 요청 수가 가장 적은 계정 선택
                    account = min(available, key=lambda a: a.active_requests)
                    account.active_requests += 1
                    account.request_count += 1
                    return account

                # 여유 있는 계정이 없으면 대기
                await self._account_available.wait()

    async def _release_account(self, account: AccountState):
        """계정 사용 완료 알림"""
        async with self._account_available:
            account.active_requests -= 1
            self._account_available.notify_all()

    async def initialize_accounts(self, project_name: str, subject_path: Path | None = None):
        """모든 계정 초기화 (프로젝트 생성 + subject 업로드)"""
        print(f"\n=== 계정 초기화 ({len(self.accounts)}개) ===")

        for acc in self.accounts:
            try:
                acc.client = Whisk(acc.cookie)
                acc.project = await acc.client.new_project(f"YouTube - {project_name}")
                print(f"  ✓ {acc.name}: 프로젝트 생성 완료")

                # Subject 업로드 (각 계정별로)
                if subject_path and subject_path.exists():
                    caption = await acc.project.caption_image(subject_path)
                    acc.subject = await acc.project.upload_subject(subject_path, caption)
                    print(f"  ✓ {acc.name}: Subject 업로드 완료")

            except Exception as e:
                print(f"  ✗ {acc.name}: 초기화 실패 - {e}")
                acc.is_available = False

        available_count = sum(1 for a in self.accounts if a.is_available)
        print(f"\n사용 가능한 계정: {available_count}개")

    async def generate_single(
        self,
        scene: dict,
        output_dir: Path,
        storyboard: dict,
        storyboard_path: str,
        scene_index: int,
        total: int,
    ) -> bool:
        """단일 이미지 생성 (계정당 동시 요청 제한)"""
        # 계정 선택 (여유 생길 때까지 대기)
        account = await self._get_next_account()

        # 랜덤 딜레이 (1~3초)
        delay = random.uniform(1.0, 3.0)
        await asyncio.sleep(delay)

        prompt = scene['prompt_en']
        image_filename = f"scene_{scene['id']:03d}.png"
        image_path = output_dir / image_filename

        print(f"[{scene_index+1}/{total}] Scene {scene['id']} ({account.name}): 생성 중...")

        try:
            # Generate image
            if account.subject:
                media = await account.project.generate_with_subject(
                    prompt=prompt,
                    subject=account.subject,
                    aspect_ratio=ImageAspectRatio.LANDSCAPE,
                )
            else:
                media = await account.project.generate_image(
                    prompt=prompt,
                    aspect_ratio=ImageAspectRatio.LANDSCAPE,
                )

            # Save image
            saved_path = media.save(output_dir)
            saved_path.rename(image_path)

            # Update scene
            async with self._lock:
                scene['image_path'] = f"../images/{image_filename}"
                scene['status'] = 'completed'
                scene.pop('error', None)

                # Save storyboard
                with open(storyboard_path, 'w', encoding='utf-8') as f:
                    json.dump(storyboard, f, ensure_ascii=False, indent=2)

            print(f"  ✓ Scene {scene['id']} 완료 ({account.name})")
            return True

        except Exception as e:
            error_msg = str(e)
            print(f"  ✗ Scene {scene['id']} 실패 ({account.name}): {error_msg}")

            # 인증 에러면 계정 비활성화
            if "401" in error_msg or "cookie" in error_msg.lower():
                account.is_available = False

            async with self._lock:
                scene['status'] = 'failed'
                scene['error'] = error_msg

                with open(storyboard_path, 'w', encoding='utf-8') as f:
                    json.dump(storyboard, f, ensure_ascii=False, indent=2)

            return False

        finally:
            # 계정 사용 완료 알림
            await self._release_account(account)


async def generate_images(
    storyboard_path: str,
    cookies_path: str,
    subject_image_path: str | None = None,
    max_per_account: int = 3,
):
    """Generate images for all pending scenes in storyboard (병렬 처리)."""

    # Load storyboard
    with open(storyboard_path, 'r', encoding='utf-8') as f:
        storyboard = json.load(f)

    # Load cookies (환경변수 우선, 없으면 파일)
    import os
    whisk_env = os.getenv('WHISK_COOKIES')
    if whisk_env:
        cookies_data = json.loads(whisk_env)
    else:
        with open(cookies_path, 'r', encoding='utf-8') as f:
            cookies_data = json.load(f)

    # Initialize account pool
    pool = AccountPool(cookies_data['accounts'], max_per_account=max_per_account)
    total_concurrent = len(pool.accounts) * max_per_account
    print(f"계정 {len(pool.accounts)}개 로드됨: {[a.name for a in pool.accounts]}")
    print(f"계정당 최대 {max_per_account}개 동시 요청 (총 {total_concurrent}개)")

    # Find subject image (character)
    if subject_image_path:
        subject_path = Path(subject_image_path)
    else:
        subject_path = find_channel_character(storyboard_path)

    if subject_path and subject_path.exists():
        print(f"\n캐릭터 이미지 발견: {subject_path.name}")
    else:
        print("\n캐릭터 이미지 없음 - 텍스트 전용 모드")
        subject_path = None

    # Initialize accounts (create projects, upload subjects)
    project_name = storyboard.get('meta', {}).get('script', 'storyboard').replace('.txt', '')
    await pool.initialize_accounts(project_name, subject_path)

    # Get output directory
    storyboard_dir = Path(storyboard_path).parent
    if storyboard_dir.name == "_intermediate":
        output_dir = storyboard_dir.parent / "images"
    else:
        output_dir = storyboard_dir / "images"
    output_dir.mkdir(exist_ok=True)

    # Filter pending scenes
    total = len(storyboard['scenes'])
    pending_scenes = [
        (i, scene) for i, scene in enumerate(storyboard['scenes'])
        if scene.get('status', 'pending') == 'pending'
    ]
    pending_count = len(pending_scenes)

    print(f"\n총 {total}개 씬 중 {pending_count}개 생성 예정\n")

    if pending_count == 0:
        print("생성할 이미지가 없습니다.")
        return

    # Generate images in parallel
    tasks = [
        pool.generate_single(
            scene=scene,
            output_dir=output_dir,
            storyboard=storyboard,
            storyboard_path=storyboard_path,
            scene_index=i,
            total=total,
        )
        for i, scene in pending_scenes
    ]

    results = await asyncio.gather(*tasks)

    # Final summary
    completed = sum(1 for s in storyboard['scenes'] if s.get('status') == 'completed')
    failed = sum(1 for s in storyboard['scenes'] if s.get('status') == 'failed')

    storyboard.setdefault('meta', {})['status'] = 'completed' if failed == 0 else 'partial'
    with open(storyboard_path, 'w', encoding='utf-8') as f:
        json.dump(storyboard, f, ensure_ascii=False, indent=2)

    print(f"\n✓ 완료! {completed}개 성공, {failed}개 실패")
    print(f"계정별 사용량: {[(a.name, a.request_count) for a in pool.accounts]}")


def main():
    parser = argparse.ArgumentParser(description='Generate images for storyboard')
    parser.add_argument('storyboard', help='Path to storyboard.json')
    parser.add_argument('--cookies', default='whisk-cookies.json',
                       help='Path to Whisk cookies file')
    parser.add_argument('--subject', '-s', default=None,
                       help='Path to subject (character) image. Auto-detected if not specified.')
    parser.add_argument('--max-per-account', '-m', type=int, default=3,
                       help='Max concurrent requests per account (default: 3)')

    args = parser.parse_args()

    asyncio.run(generate_images(
        storyboard_path=args.storyboard,
        cookies_path=args.cookies,
        subject_image_path=args.subject,
        max_per_account=args.max_per_account,
    ))


if __name__ == '__main__':
    main()
