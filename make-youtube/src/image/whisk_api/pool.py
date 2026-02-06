"""계정 풀 관리 및 병렬 이미지 생성"""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field
from typing import Callable, TypeVar

from .client import Whisk
from .constants import ImageAspectRatio, ImageGenerationModel
from .media import Media
from .project import Project

T = TypeVar("T")


@dataclass
class AccountStatus:
    """계정 상태 추적"""
    name: str
    cookie: str
    client: Whisk | None = None
    projects: dict[str, Project] | None = None
    request_count: int = 0
    is_available: bool = True
    last_error: str | None = None

    def __post_init__(self):
        if self.projects is None:
            self.projects = {}


@dataclass
class PoolConfig:
    """풀 설정"""
    max_concurrent: int = 3
    min_delay: float = 1.0
    max_delay: float = 3.0
    max_retries: int = 2
    backoff_multiplier: float = 2.0


@dataclass
class GenerationResult:
    """생성 결과"""
    success: bool
    account_name: str
    media: Media | None = None
    all_media: list[Media] | None = None
    error: str | None = None
    prompt: str = ""


class AccountPool:
    """
    여러 계정을 관리하고 병렬로 이미지를 생성하는 풀.

    Usage:
        from whisk_api import AccountPool

        pool = AccountPool({
            "main": "cookie1...",
            "sub1": "cookie2...",
        })

        # 단일 이미지 생성
        result = await pool.generate("A cute cat")

        # 여러 이미지 병렬 생성
        results = await pool.generate_batch([
            "A cute cat",
            "A happy dog",
        ])
    """

    def __init__(
        self,
        accounts: dict[str, str],
        config: PoolConfig | None = None,
        project_name: str | None = None,
    ):
        """
        Args:
            accounts: 계정 딕셔너리 {"이름": "쿠키", ...}
            config: 풀 설정
            project_name: 기본 프로젝트명
        """
        self.config = config or PoolConfig()
        self._accounts: list[AccountStatus] = [
            AccountStatus(name=name, cookie=cookie)
            for name, cookie in accounts.items()
        ]
        self._current_index = 0
        self._semaphore = asyncio.Semaphore(self.config.max_concurrent)
        self._default_project_name = project_name

    async def _get_project(self, account: AccountStatus, project_name: str | None = None) -> Project:
        """계정의 프로젝트 가져오기 (없으면 생성)"""
        if account.client is None:
            account.client = Whisk(account.cookie)

        name = project_name or self._default_project_name or "Whisk Generation"

        if name in account.projects:
            return account.projects[name]

        project = await account.client.new_project(name)
        account.projects[name] = project
        return project

    def _get_next_account(self) -> AccountStatus | None:
        """라운드로빈으로 다음 사용 가능한 계정 반환"""
        available = [a for a in self._accounts if a.is_available]
        if not available:
            return None

        account = min(available, key=lambda a: a.request_count)
        account.request_count += 1
        return account

    async def _random_delay(self) -> None:
        """봇 탐지 회피를 위한 랜덤 딜레이"""
        delay = random.uniform(self.config.min_delay, self.config.max_delay)
        await asyncio.sleep(delay)

    async def _generate_single(
        self,
        prompt: str,
        aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE,
        model: ImageGenerationModel = ImageGenerationModel.IMAGEN_3_5,
        account: AccountStatus | None = None,
        project_name: str | None = None,
        return_all: bool = False,
    ) -> GenerationResult:
        """단일 이미지 생성 (내부용)"""
        if account is None:
            account = self._get_next_account()

        if account is None:
            return GenerationResult(
                success=False,
                account_name="none",
                prompt=prompt,
                error="사용 가능한 계정이 없습니다",
            )

        async with self._semaphore:
            for attempt in range(self.config.max_retries + 1):
                try:
                    project = await self._get_project(account, project_name)
                    await self._random_delay()

                    result = await project.generate_image(
                        prompt=prompt,
                        aspect_ratio=aspect_ratio,
                        model=model,
                        return_all=return_all,
                    )

                    if return_all:
                        return GenerationResult(
                            success=True,
                            account_name=account.name,
                            media=result[0] if result else None,
                            all_media=result,
                            prompt=prompt,
                        )
                    else:
                        return GenerationResult(
                            success=True,
                            account_name=account.name,
                            media=result,
                            prompt=prompt,
                        )

                except Exception as e:
                    error_msg = str(e)
                    account.last_error = error_msg

                    if "401" in error_msg or "cookie" in error_msg.lower():
                        account.is_available = False
                        break

                    if attempt < self.config.max_retries:
                        backoff = self.config.min_delay * (self.config.backoff_multiplier ** attempt)
                        await asyncio.sleep(backoff)

            return GenerationResult(
                success=False,
                account_name=account.name,
                prompt=prompt,
                error=account.last_error,
            )

    async def generate(
        self,
        prompt: str,
        aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE,
        model: ImageGenerationModel = ImageGenerationModel.IMAGEN_3_5,
        project_name: str | None = None,
        return_all: bool = False,
    ) -> GenerationResult:
        """단일 이미지 생성. 자동으로 계정 선택."""
        return await self._generate_single(
            prompt, aspect_ratio, model,
            project_name=project_name,
            return_all=return_all,
        )

    async def generate_batch(
        self,
        prompts: list[str],
        aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE,
        model: ImageGenerationModel = ImageGenerationModel.IMAGEN_3_5,
        project_name: str | None = None,
        return_all: bool = False,
        on_complete: Callable[[GenerationResult], None] | None = None,
    ) -> list[GenerationResult]:
        """여러 이미지를 병렬로 생성."""
        async def generate_with_callback(prompt: str) -> GenerationResult:
            result = await self._generate_single(
                prompt, aspect_ratio, model,
                project_name=project_name,
                return_all=return_all,
            )
            if on_complete:
                on_complete(result)
            return result

        tasks = [generate_with_callback(p) for p in prompts]
        return await asyncio.gather(*tasks)

    def get_stats(self) -> dict:
        """풀 상태 통계"""
        return {
            "total_accounts": len(self._accounts),
            "available_accounts": sum(1 for a in self._accounts if a.is_available),
            "total_requests": sum(a.request_count for a in self._accounts),
            "accounts": [
                {
                    "name": a.name,
                    "available": a.is_available,
                    "requests": a.request_count,
                    "last_error": a.last_error,
                }
                for a in self._accounts
            ],
        }

    def reset_account(self, name: str) -> bool:
        """특정 계정 재활성화"""
        for account in self._accounts:
            if account.name == name:
                account.is_available = True
                account.last_error = None
                account.projects = {}
                return True
        return False

    def set_project_name(self, name: str) -> None:
        """기본 프로젝트명 변경"""
        self._default_project_name = name

    def add_account(self, name: str, cookie: str) -> None:
        """계정 추가"""
        self._accounts.append(AccountStatus(name=name, cookie=cookie))
