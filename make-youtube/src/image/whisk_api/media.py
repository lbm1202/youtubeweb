from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .constants import (
    ImageAspectRatio,
    MediaType,
    VideoGenerationModel,
)
from .utils import base64_to_bytes, request

if TYPE_CHECKING:
    from .account import Account


@dataclass
class MediaConfig:
    seed: int
    prompt: str
    workflow_id: str
    encoded_media: str
    media_generation_id: str
    media_type: MediaType
    aspect_ratio: ImageAspectRatio
    model: str
    account: Account
    refined: bool = False


class Media:
    """Represents a generated image or video."""

    def __init__(self, config: MediaConfig):
        if not config.encoded_media or not config.encoded_media.strip():
            raise ValueError("Invalid or empty media")

        self.seed = config.seed
        self.prompt = config.prompt
        self.workflow_id = config.workflow_id
        self.encoded_media = config.encoded_media
        self.media_generation_id = config.media_generation_id
        self.media_type = config.media_type
        self.aspect_ratio = config.aspect_ratio
        self.model = config.model
        self.refined = config.refined
        self._account = config.account

    async def refine(self, edit_instruction: str) -> Media:
        """Edit/refine an image using the given instruction.

        Args:
            edit_instruction: Description of the edit to apply (e.g., "Make it snowy")

        Returns:
            A new Media object with the refined image
        """
        if self.media_type == MediaType.VIDEO:
            raise ValueError("Cannot refine a video")

        result = await request(
            url="https://labs.google/fx/api/trpc/backbone.editImage",
            headers={"cookie": self._account.get_cookie()},
            body={
                "json": {
                    "clientContext": {"workflowId": self.workflow_id},
                    "imageModelSettings": {
                        "aspectRatio": self.aspect_ratio.value if isinstance(self.aspect_ratio, ImageAspectRatio) else self.aspect_ratio,
                        "imageModel": "GEM_PIX",
                    },
                    "editInput": {
                        "caption": self.prompt,
                        "userInstruction": edit_instruction,
                        "seed": None,
                        "safetyMode": None,
                        "originalMediaGenerationId": self.media_generation_id,
                        "mediaInput": {
                            "mediaCategory": "MEDIA_CATEGORY_BOARD",
                            "rawBytes": self.encoded_media,
                        },
                    },
                },
                "meta": {
                    "values": {
                        "editInput.seed": ["undefined"],
                        "editInput.safetyMode": ["undefined"],
                    }
                },
            },
        )

        img = result["imagePanels"][0]["generatedImages"][0]

        return Media(
            MediaConfig(
                seed=self.seed,
                prompt=img["prompt"],
                workflow_id=img.get("workflowId", self.workflow_id),
                encoded_media=img["encodedImage"],
                media_generation_id=self.media_generation_id,
                media_type=MediaType.IMAGE,
                aspect_ratio=img["aspectRatio"],
                model=img["imageModel"],
                account=self._account,
                refined=True,
            )
        )

    async def animate(
        self,
        video_script: str,
        model: VideoGenerationModel = VideoGenerationModel.VEO_FAST_3_1,
    ) -> Media:
        """Convert image to video animation.

        Args:
            video_script: Description of the animation (e.g., "Camera slowly zooms in")
            model: Video generation model to use

        Returns:
            A new Media object with the generated video

        Note:
            Only landscape images can be animated.
        """
        if self.media_type == MediaType.VIDEO:
            raise ValueError("Cannot animate a video")

        aspect = self.aspect_ratio
        if isinstance(aspect, str):
            is_landscape = aspect == "IMAGE_ASPECT_RATIO_LANDSCAPE"
        else:
            is_landscape = aspect == ImageAspectRatio.LANDSCAPE

        if not is_landscape:
            raise ValueError("Only landscape images can be animated")

        # Start video generation
        token = await self._account.get_token()
        video_status = await request(
            url="https://aisandbox-pa.googleapis.com/v1/whisk:generateVideo",
            headers={"Authorization": f"Bearer {token}"},
            body={
                "promptImageInput": {
                    "prompt": self.prompt,
                    "rawBytes": self.encoded_media,
                },
                "modelNameType": model.value,
                "modelKey": "",
                "userInstructions": video_script,
                "loopVideo": False,
                "clientContext": {"workflowId": self.workflow_id},
            },
        )

        operation_id = video_status["operation"]["operation"]["name"]

        # Poll for completion (up to 3 minutes)
        max_attempts = 60
        for attempt in range(max_attempts):
            await asyncio.sleep(3)

            token = await self._account.get_token()
            result = await request(
                url="https://aisandbox-pa.googleapis.com/v1:runVideoFxSingleClipsStatusCheck",
                headers={"Authorization": f"Bearer {token}"},
                body={"operations": [{"operation": {"name": operation_id}}]},
            )

            status = result.get("status", "UNKNOWN")

            if status == "MEDIA_GENERATION_STATUS_SUCCESSFUL":
                op = result.get("operations", [{}])[0]
                video = op.get("metadata", {}).get("video", {})

                raw_bytes = op.get("rawBytes") or result.get("rawBytes", "")
                media_id = op.get("mediaGenerationId") or result.get("mediaGenerationId", "")

                return Media(
                    MediaConfig(
                        seed=video.get("seed", 0),
                        prompt=video.get("prompt", self.prompt),
                        workflow_id=self.workflow_id,
                        encoded_media=raw_bytes,
                        media_generation_id=media_id,
                        media_type=MediaType.VIDEO,
                        aspect_ratio=video.get("aspectRatio", self.aspect_ratio),
                        model=video.get("model", "VEO"),
                        account=self._account,
                    )
                )

            if status == "MEDIA_GENERATION_STATUS_FAILED":
                raise Exception(f"Video generation failed: {result}")

        raise TimeoutError("Video generation timed out after 3 minutes")

    def save(self, directory: str | Path = ".", filename: str | None = None) -> Path:
        """Save the media to disk.

        Args:
            directory: Directory to save the file in
            filename: Optional filename (auto-generated if not provided)

        Returns:
            Path to the saved file
        """
        dir_path = Path(directory)
        dir_path.mkdir(parents=True, exist_ok=True)

        extension = "mp4" if self.media_type == MediaType.VIDEO else "png"
        media_bytes = base64_to_bytes(self.encoded_media)

        if filename:
            file_path = dir_path / filename
        else:
            timestamp = int(__import__("time").time() * 1000)
            uuid_short = self.media_generation_id[:4] if self.media_generation_id else "xxxx"
            file_path = dir_path / f"img_{timestamp}_{uuid_short}.{extension}"

        file_path.write_bytes(media_bytes)

        return file_path
