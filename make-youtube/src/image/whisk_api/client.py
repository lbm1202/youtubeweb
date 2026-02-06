from __future__ import annotations

from datetime import datetime

from .account import Account
from .constants import MediaType
from .media import Media, MediaConfig
from .project import Project
from .utils import request


class Whisk:
    """Main client for interacting with Google Whisk API."""

    def __init__(self, cookie: str, auth_token: str | None = None):
        """Initialize Whisk client.

        Args:
            cookie: Google account cookie from labs.google
            auth_token: Optional pre-existing auth token
        """
        self.account = Account(cookie, auth_token)

    async def new_project(self, project_name: str | None = None) -> Project:
        """Create a new project/workflow.

        Args:
            project_name: Name for the project (auto-generated if not provided)

        Returns:
            A Project object for generating images
        """
        if not project_name or not project_name.strip():
            project_name = f"New Project - {datetime.now().strftime('%Y-%m-%d')}"

        result = await request(
            url="https://labs.google/fx/api/trpc/media.createOrUpdateWorkflow",
            headers={"cookie": self.account.get_cookie()},
            body={
                "json": {
                    "workflowMetadata": {"workflowName": project_name}
                }
            },
        )

        return Project(result["workflowId"], self.account)

    @staticmethod
    async def get_media(media_id: str, account: Account) -> Media:
        """Fetch an existing media by its ID.

        Args:
            media_id: The unique media generation ID
            account: Account object for authentication

        Returns:
            A Media object containing the fetched media
        """
        if not media_id or not media_id.strip():
            raise ValueError("Invalid or missing media ID")

        token = await account.get_token()

        # API key is hardcoded in original implementation
        api_key = "AIzaSyBtrm0o5ab1c-Ec8ZuLcGt3oJAA5VWt3pY"

        result = await request(
            url=f"https://aisandbox-pa.googleapis.com/v1/media/{media_id}?key={api_key}",
            headers={
                "Referer": "https://labs.google/",
                "Authorization": f"Bearer {token}",
            },
        )

        media_data = result.get("image") or result.get("video")
        media_type = MediaType.VIDEO if "video" in result else MediaType.IMAGE

        return Media(
            MediaConfig(
                seed=media_data["seed"],
                prompt=media_data["prompt"],
                workflow_id=media_data.get("workflowId", ""),
                encoded_media=media_data.get("encodedImage") or media_data.get("encodedVideo"),
                media_generation_id=result["mediaGenerationId"]["mediaType"],
                media_type=media_type,
                aspect_ratio=media_data["aspectRatio"],
                model=media_data.get("modelNameType") or media_data.get("model"),
                account=account,
            )
        )

    @staticmethod
    async def delete_media(media_id: str | list[str], account: Account) -> None:
        """Delete generated media.

        Args:
            media_id: Single media ID or list of IDs to delete
            account: Account object for authentication
        """
        if isinstance(media_id, str):
            media_id = [media_id]

        await request(
            url="https://labs.google/fx/api/trpc/media.deleteMedia",
            headers={"cookie": account.get_cookie()},
            body={"json": {"names": media_id}},
        )
