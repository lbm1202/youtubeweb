from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

import httpx


async def request(
    url: str,
    headers: dict[str, str] | None = None,
    body: dict[str, Any] | None = None,
    method: str | None = None,
) -> Any:
    """Make an HTTP request and return JSON response."""
    if method is None:
        method = "POST" if body else "GET"

    # Add required headers for Google Labs
    if headers is None:
        headers = {}
    headers.setdefault("Origin", "https://labs.google")
    headers.setdefault("Referer", "https://labs.google/fx/tools/whisk")

    async with httpx.AsyncClient() as client:
        response = await client.request(
            method=method,
            url=url,
            headers=headers,
            json=body,
            timeout=60.0,
        )

        if not response.is_success:
            raise Exception(f"API Error ({response.status_code}): {response.text}")

        data = response.json()

        # Handle nested response structure from trpc endpoints
        if "result" in data and "data" in data["result"]:
            return data["result"]["data"]["json"].get("result", data["result"]["data"]["json"])

        return data


def image_to_base64(image_path: str | Path) -> str:
    """Convert an image file to base64 string with data URI prefix."""
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    extension = path.suffix.lower().lstrip(".")
    mime_types = {
        "jpg": "jpeg",
        "jpeg": "jpeg",
        "png": "png",
        "gif": "gif",
        "webp": "webp",
    }

    mime_type = mime_types.get(extension, extension)

    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    return f"data:image/{mime_type};base64,{encoded}"


def base64_to_bytes(encoded_media: str) -> bytes:
    """Convert base64 string (with or without data URI prefix) to bytes."""
    # Remove data URI prefix if present
    if "," in encoded_media:
        encoded_media = encoded_media.split(",")[1]

    return base64.b64decode(encoded_media)
