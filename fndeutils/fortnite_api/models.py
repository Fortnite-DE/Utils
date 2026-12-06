from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TypedDict


class UserSearchPlatform(StrEnum):
    EPIC = "epic"
    PLAYSTATION = "psn"
    XBOX = "xbl"
    STEAM = "steam"
    SWITCH = "nsw"


@dataclass(frozen=True)
class ExternalAuth:
    type: str
    display_name: str


@dataclass(frozen=True)
class Player:
    id: str
    epic_display_name: str = field(compare=False)
    external_auths: tuple[ExternalAuth, ...] = field(compare=False)

    @property
    def display_name(self) -> str:
        return self.epic_display_name or next(
            (auth.display_name for auth in self.external_auths if auth.display_name),
            self.id,
        )

    def __str__(self) -> str:
        return self.display_name


class ExternalAuthResponse(TypedDict):
    type: str
    display_name: str


class UserResponse(TypedDict):
    id: str
    display_name: str
    external_auths: list[ExternalAuthResponse]


class UserSearchMatch(TypedDict):
    value: str
    platform: str


class UserSearchResult(UserResponse):
    matches: list[UserSearchMatch]


class RankedStats(TypedDict):
    account_id: str
    ranking_type: str
    last_updated: str
    current_division: int
    highest_division: int
    promotion_progress: float
    current_player_ranking: int | None


def is_account_id(value: str) -> bool:
    return re.fullmatch(r"[a-fA-F0-9]{32}", value) is not None


def parse_user(data: UserResponse) -> Player:
    return Player(
        id=data["id"],
        epic_display_name=data["display_name"],
        external_auths=tuple(
            ExternalAuth(auth["type"], auth["display_name"])
            for auth in data["external_auths"]
        ),
    )


def parse_search_result(result: UserSearchResult) -> Player:
    user = parse_user(result)
    matches = tuple(
        ExternalAuth(match["platform"], match["value"])
        for match in result["matches"]
        if match["platform"] != UserSearchPlatform.EPIC
    )
    epic_name = user.epic_display_name or next(
        (
            match["value"]
            for match in result["matches"]
            if match["platform"] == UserSearchPlatform.EPIC
        ),
        "",
    )
    return Player(
        user.id, epic_name, tuple(dict.fromkeys(user.external_auths + matches))
    )
