from __future__ import annotations

from collections.abc import Iterable, Mapping
from contextlib import suppress
from datetime import datetime
from itertools import islice
from typing import cast
from urllib.parse import quote

from aiohttp import ClientSession, ClientTimeout
from yarl import URL

from .errors import Forbidden, FortniteAPIError, NotFound
from .models import (
    Player,
    RankedStats,
    UserResponse,
    UserSearchPlatform,
    UserSearchResult,
    is_account_id,
    parse_search_result,
    parse_user,
)


class FortniteAPI:
    def __init__(self, base_url: str, api_key: str) -> None:
        url = URL(base_url)
        if (
            url.scheme not in {"http", "https"}
            or not url.host
            or (url.user is not None or url.query_string or url.fragment)
        ):
            raise ValueError("A valid Fortnite API base URL is required")
        self._base_url = url
        self._session = ClientSession(
            headers={"X-API-Key": api_key}, timeout=ClientTimeout(total=15)
        )

    async def close(self) -> None:
        await self._session.close()

    async def _request(
        self,
        method: str,
        *path: str,
        params: Mapping[str, str] | list[tuple[str, str]] | None = None,
        payload: dict[str, list[str]] | None = None,
    ) -> object:
        suffix = "/".join(quote(part, safe="") for part in path)
        url = self._base_url.with_path(
            f"{self._base_url.raw_path.rstrip('/')}/{suffix}", encoded=True
        )
        async with self._session.request(
            method, url, params=params, json=payload, allow_redirects=False
        ) as response:
            if 200 <= response.status < 300:
                return cast(object, await response.json())

            error_id = None
            with suppress(ValueError):
                data = cast(object, await response.json(content_type=None))
                if isinstance(data, dict):
                    value = cast(dict[str, object], data).get("id")
                    if isinstance(value, str):
                        error_id = value
            if response.status == 404:
                raise NotFound(error_id)
            if response.status == 403:
                raise Forbidden(error_id)
            raise FortniteAPIError(response.status, error_id)

    async def fetch_user(self, query: str) -> Player | None:
        if is_account_id(query):
            path = ("public", "users", query.lower())
        elif 3 <= len(query) <= 16:
            path = ("public", "users", "display-name", query)
        else:
            return None
        with suppress(NotFound):
            return parse_user(cast(UserResponse, await self._request("GET", *path)))
        return None

    async def fetch_users(self, account_ids: Iterable[str]) -> list[Player]:
        users: list[Player] = []
        ids = iter(dict.fromkeys(account_id.lower() for account_id in account_ids))
        while batch := list(islice(ids, 100)):
            data = await self._request(
                "GET",
                "public",
                "users",
                params=[("accountId", account_id) for account_id in batch],
            )
            users.extend(parse_user(user) for user in cast(list[UserResponse], data))
        return users

    async def search_users(
        self, prefix: str, platform: UserSearchPlatform = UserSearchPlatform.EPIC
    ) -> list[Player]:
        data = await self._request(
            "GET",
            "public",
            "users",
            "search",
            params={"prefix": prefix, "platform": platform.value},
        )
        return [
            parse_search_result(result) for result in cast(list[UserSearchResult], data)
        ]

    async def fetch_br_stats(self, account_id: str) -> dict[str, int]:
        data = await self._request("GET", "public", "stats", account_id)
        return cast(dict[str, int], data)

    async def fetch_battlepass_level(
        self, account_id: str, *, season: int, start: datetime
    ) -> float | None:
        levels = await self.fetch_multiple_battlepass_levels(
            [account_id], season=season, start=start
        )
        if account_id not in levels:
            raise Forbidden("public_stats_private")
        return levels[account_id]

    async def fetch_multiple_battlepass_levels(
        self, account_ids: Iterable[str], *, season: int, start: datetime
    ) -> dict[str, float | None]:
        ids = list(dict.fromkeys(account_ids))
        if not ids:
            return {}
        stat = f"s{season}_social_bp_level"
        data = await self._request(
            "POST",
            "public",
            "stats",
            "bulk",
            params={"start": start.isoformat()},
            payload={"accountIds": ids, "stats": [stat]},
        )
        return {
            account_id: stats[stat] / 100 if stat in stats else None
            for account_id, stats in cast(dict[str, dict[str, int]], data).items()
        }

    async def fetch_ranked_stats(
        self, account_id: str, *, ends_after: datetime
    ) -> list[RankedStats]:
        data = await self._request(
            "GET",
            "public",
            "ranked",
            "stats",
            account_id,
            params={"endsAfter": ends_after.isoformat()},
        )
        return cast(list[RankedStats], data)
