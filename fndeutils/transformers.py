from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import app_commands
from redbot.core import commands

from .fortnite_api import PlayerTransformer

if TYPE_CHECKING:
    from redbot.core.bot import Red

__all__ = [
    "CustomEmojiTransformer",
    "PlayerTransformer",
]


class CustomEmojiTransformer(app_commands.Transformer):
    async def transform(
        self, interaction: discord.Interaction[Red], value: str, /
    ) -> discord.PartialEmoji:
        ctx = await commands.Context.from_interaction(interaction)
        emoji = await commands.PartialEmojiConverter().convert(ctx, value)
        return emoji
