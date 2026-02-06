from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx


class Account:
    """Manages Google authentication for Whisk API."""

    def __init__(self, cookie: str, auth_token: str | None = None):
        if not cookie or not cookie.strip():
            raise ValueError("Invalid cookie provided")

        self._cookie = cookie.strip()
        self._auth_token = auth_token.strip() if auth_token else None
        self._expiry_date = datetime.now() + timedelta(hours=3)
        self._user_name: str | None = None
        self._user_email: str | None = None

    async def refresh(self) -> None:
        """Refresh the authentication token."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://labs.google/fx/api/auth/session",
                headers={"cookie": self._cookie},
                timeout=30.0,
            )

            if not response.is_success:
                raise Exception(f"Failed to refresh session: {response.text}")

            session = response.json()

            if session.get("error") == "ACCESS_TOKEN_REFRESH_NEEDED":
                raise Exception("New cookie is required")

            self._auth_token = session["access_token"]
            self._expiry_date = datetime.fromisoformat(
                session["expires"].replace("Z", "+00:00")
            )
            self._user_name = session.get("user", {}).get("name")
            self._user_email = session.get("user", {}).get("email")

    def is_expired(self) -> bool:
        """Check if the token is expired or about to expire."""
        if not self._auth_token or not self._expiry_date:
            return True

        # 30 second buffer to prevent mid-request expiry
        return datetime.now(timezone.utc) >= self._expiry_date - timedelta(seconds=30)

    async def get_token(self) -> str:
        """Get a valid authentication token, refreshing if necessary."""
        if self.is_expired():
            await self.refresh()

        if not self._auth_token:
            raise Exception("No auth token available")

        return self._auth_token

    def get_cookie(self) -> str:
        """Get the stored cookie."""
        return self._cookie

    def __str__(self) -> str:
        if self.is_expired():
            return "No account found, might need a refresh."

        return (
            f"Username: {self._user_name}\n"
            f"Email: {self._user_email}\n"
            f"Cookie: {self._cookie[:5]}{'*' * 10}\n"
            f"Auth Token: {self._auth_token[:5] if self._auth_token else 'None'}{'*' * 10}"
        )
