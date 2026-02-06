from __future__ import annotations

import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .constants import ImageAspectRatio, ImageGenerationModel, MediaType
from .media import Media, MediaConfig
from .utils import request, image_to_base64

if TYPE_CHECKING:
    from .account import Account


@dataclass
class PromptConfig:
    prompt: str
    seed: int = 0
    aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE
    model: ImageGenerationModel = ImageGenerationModel.IMAGEN_3_5


@dataclass
class SubjectConfig:
    """Configuration for a subject (character) image."""
    media_generation_id: str
    caption: str


class Project:
    """Represents a Whisk project/workflow."""

    def __init__(self, project_id: str, account: Account):
        if not project_id or not project_id.strip():
            raise ValueError("Project ID is invalid or missing")

        self.project_id = project_id
        self._account = account

    async def generate_image(
        self,
        prompt: str | PromptConfig,
        seed: int = 0,
        aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE,
        model: ImageGenerationModel = ImageGenerationModel.IMAGEN_3_5,
        return_all: bool = False,
    ) -> Media | list[Media]:
        """Generate image(s) from a text prompt.

        Args:
            prompt: Text description of the image, or a PromptConfig object
            seed: Random seed for reproducibility (0 for random)
            aspect_ratio: Image aspect ratio (SQUARE, PORTRAIT, LANDSCAPE)
            model: Image generation model to use
            return_all: If True, return all generated images (usually 2).
                       If False, return only the first one.

        Returns:
            A Media object, or list of Media if return_all=True
        """
        if isinstance(prompt, PromptConfig):
            config = prompt
        else:
            config = PromptConfig(
                prompt=prompt,
                seed=seed,
                aspect_ratio=aspect_ratio,
                model=model,
            )

        if not config.prompt or not config.prompt.strip():
            raise ValueError("Prompt is required")

        token = await self._account.get_token()

        result = await request(
            url="https://aisandbox-pa.googleapis.com/v1/whisk:generateImage",
            headers={"Authorization": f"Bearer {token}"},
            body={
                "clientContext": {"workflowId": self.project_id},
                "imageModelSettings": {
                    "imageModel": config.model.value,
                    "aspectRatio": config.aspect_ratio.value,
                },
                "seed": config.seed,
                "prompt": config.prompt,
                "mediaCategory": "MEDIA_CATEGORY_BOARD",
            },
        )

        generated_images = result["imagePanels"][0]["generatedImages"]

        def to_media(img: dict) -> Media:
            return Media(
                MediaConfig(
                    seed=img["seed"],
                    prompt=img["prompt"],
                    workflow_id=img.get("workflowId", result.get("workflowId", self.project_id)),
                    encoded_media=img["encodedImage"],
                    media_generation_id=img["mediaGenerationId"],
                    media_type=MediaType.IMAGE,
                    aspect_ratio=img["aspectRatio"],
                    model=img["imageModel"],
                    account=self._account,
                )
            )

        if return_all:
            return [to_media(img) for img in generated_images]

        return to_media(generated_images[0])

    async def delete(self) -> None:
        """Delete the project and all its media."""
        await request(
            url="https://labs.google/fx/api/trpc/media.deleteMedia",
            headers={"cookie": self._account.get_cookie()},
            body={
                "json": {
                    "parent": "userProject/",
                    "names": [self.project_id],
                }
            },
        )

    async def caption_image(self, image_path: str | Path) -> str:
        """Generate a caption for an image using Whisk AI.

        Args:
            image_path: Path to the image file

        Returns:
            AI-generated caption describing the image
        """
        raw_bytes = image_to_base64(image_path)
        session_id = f";{int(time.time() * 1000)}"

        result = await request(
            url="https://labs.google/fx/api/trpc/backbone.captionImage",
            headers={"cookie": self._account.get_cookie()},
            body={
                "json": {
                    "clientContext": {
                        "sessionId": session_id,
                        "workflowId": self.project_id,
                    },
                    "captionInput": {
                        "candidatesCount": 1,
                        "mediaInput": {
                            "mediaCategory": "MEDIA_CATEGORY_SUBJECT",
                            "rawBytes": raw_bytes,
                        },
                    },
                }
            },
        )

        # Response: {"candidates": [{"output": "caption text", "mediaGenerationId": ""}]}
        if isinstance(result, dict) and "candidates" in result:
            candidates = result.get("candidates", [])
            if candidates:
                return candidates[0].get("output", "")

        return ""

    async def upload_subject(
        self,
        image_path: str | Path,
        caption: str | None = None,
    ) -> SubjectConfig:
        """Upload a subject image for consistent character generation.

        Args:
            image_path: Path to the subject image file
            caption: Optional caption. If not provided, auto-generates using caption_image()

        Returns:
            SubjectConfig with media_generation_id and caption
        """
        # Auto-generate caption if not provided
        if caption is None:
            caption = await self.caption_image(image_path)

        raw_bytes = image_to_base64(image_path)
        session_id = f";{int(time.time() * 1000)}"

        result = await request(
            url="https://labs.google/fx/api/trpc/backbone.uploadImage",
            headers={"cookie": self._account.get_cookie()},
            body={
                "json": {
                    "clientContext": {
                        "workflowId": self.project_id,
                        "sessionId": session_id,
                    },
                    "uploadMediaInput": {
                        "mediaCategory": "MEDIA_CATEGORY_SUBJECT",
                        "rawBytes": raw_bytes,
                    },
                    "caption": caption,
                }
            },
        )

        # Response: {"uploadMediaGenerationId": "..."}
        media_generation_id = result.get("uploadMediaGenerationId", "")

        return SubjectConfig(
            media_generation_id=media_generation_id,
            caption=caption,
        )

    async def generate_with_subject(
        self,
        prompt: str,
        subject: SubjectConfig,
        seed: int = 0,
        aspect_ratio: ImageAspectRatio = ImageAspectRatio.LANDSCAPE,
        return_all: bool = False,
    ) -> Media | list[Media]:
        """Generate image(s) with a subject (character) reference.

        Args:
            prompt: Text description of the scene
            subject: SubjectConfig from upload_subject()
            seed: Random seed (0 for random)
            aspect_ratio: Image aspect ratio
            return_all: If True, return all generated images

        Returns:
            A Media object, or list of Media if return_all=True
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt is required")

        if seed == 0:
            seed = random.randint(1, 10000)

        token = await self._account.get_token()
        session_id = f";{int(time.time() * 1000)}"

        # Map aspect ratio to runImageRecipe format
        aspect_ratio_map = {
            ImageAspectRatio.SQUARE: "IMAGE_ASPECT_RATIO_SQUARE",
            ImageAspectRatio.PORTRAIT: "IMAGE_ASPECT_RATIO_PORTRAIT",
            ImageAspectRatio.LANDSCAPE: "IMAGE_ASPECT_RATIO_LANDSCAPE",
        }

        result = await request(
            url="https://aisandbox-pa.googleapis.com/v1/whisk:runImageRecipe",
            headers={"Authorization": f"Bearer {token}"},
            body={
                "clientContext": {
                    "workflowId": self.project_id,
                    "tool": "BACKBONE",
                    "sessionId": session_id,
                },
                "seed": seed,
                "imageModelSettings": {
                    "imageModel": "GEM_PIX",
                    "aspectRatio": aspect_ratio_map.get(aspect_ratio, "IMAGE_ASPECT_RATIO_LANDSCAPE"),
                },
                "userInstruction": prompt,
                "recipeMediaInputs": [
                    {
                        "caption": subject.caption,
                        "mediaInput": {
                            "mediaCategory": "MEDIA_CATEGORY_SUBJECT",
                            "mediaGenerationId": subject.media_generation_id,
                        },
                    }
                ],
            },
        )

        generated_images = result["imagePanels"][0]["generatedImages"]

        def to_media(img: dict) -> Media:
            return Media(
                MediaConfig(
                    seed=img["seed"],
                    prompt=img.get("prompt", prompt),
                    workflow_id=img.get("workflowId", result.get("workflowId", self.project_id)),
                    encoded_media=img["encodedImage"],
                    media_generation_id=img["mediaGenerationId"],
                    media_type=MediaType.IMAGE,
                    aspect_ratio=img.get("aspectRatio", aspect_ratio.value),
                    model=img.get("imageModel", "GEM_PIX"),
                    account=self._account,
                )
            )

        if return_all:
            return [to_media(img) for img in generated_images]

        return to_media(generated_images[0])
