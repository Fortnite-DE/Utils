from __future__ import annotations

import asyncio
from contextlib import suppress
from typing import TYPE_CHECKING, cast

import discord
from discord import app_commands
from discord.ext import commands

from ..errors import BotMissingCog, InvalidPlayerName
from .client import FortniteAPI
from .errors import NotFound
from .models import Player, is_account_id

if TYPE_CHECKING:
    from redbot.core.bot import Red


class PlayerTransformer(app_commands.Transformer, commands.Converter[Player]):
    async def autocomplete(
        self, interaction: discord.Interaction, current: str | int | float
    ) -> list[app_commands.Choice[str | int | float]]:
        if not isinstance(current, str):
            return []

        current = current.strip()
        if not is_account_id(current) and not 3 <= len(current) <= 16:
            return []

        client = self._get_client(interaction.client)
        if client is not None:
            with suppress(TimeoutError):
                async with asyncio.timeout(2.5):
                    if is_account_id(current):
                        player = await client.fetch_user(current)
                        if player is None:
                            return []
                        return [
                            app_commands.Choice(name=str(player)[:100], value=player.id)
                        ]
                    return self.fmt_options(current, await client.search_users(current))

        return [app_commands.Choice(name=current, value=current)]

    async def transform(self, interaction: discord.Interaction, value: str) -> Player:
        return await self._resolve(interaction.client, value)

    async def convert(
        self,
        ctx: commands.Context[commands.Bot | commands.AutoShardedBot],
        argument: str,
    ) -> Player:
        return await self._resolve(ctx.bot, argument)

    @staticmethod
    def _get_client(bot: discord.Client) -> FortniteAPI | None:
        client = getattr(cast("Red", bot).get_cog("Epic"), "api", None)
        return client if isinstance(client, FortniteAPI) else None

    @classmethod
    async def _resolve(cls, bot: discord.Client, value: str) -> Player:
        client = cls._get_client(bot)
        if client is None:
            raise BotMissingCog(["Epic"])

        query = value.strip()
        if not is_account_id(query) and not 3 <= len(query) <= 16:
            raise InvalidPlayerName(query)

        player = await client.fetch_user(query)
        if player is None:
            raise NotFound()
        return player

    @staticmethod
    def fmt_options(
        current: str, players: list[Player]
    ) -> list[app_commands.Choice[str | int | float]]:
        options: list[app_commands.Choice[str | int | float]] = []
        player_ids: set[str] = set()
        query = current.casefold()
        for player in players:
            if player.id in player_ids:
                continue

            displayed_name = str(player)
            if query not in displayed_name.casefold():
                external_name = None
                for external_auth in player.external_auths:
                    if (
                        external_auth.display_name
                        and query in external_auth.display_name.casefold()
                    ):
                        platform = (
                            external_auth.type.replace("xbl", "XBox")
                            .replace("psn", "Playstation")
                            .capitalize()
                        )
                        external_name = f"{external_auth.display_name} ({platform})"
                if not external_name:
                    continue
                displayed_name = external_name

            options.append(
                app_commands.Choice(name=displayed_name[:100], value=player.id)
            )
            player_ids.add(player.id)
            if len(options) == 25:
                break
        return options
