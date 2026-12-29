import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.ban import ban_main
from libs.util.utils import wordlike_to_time

class Ban(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["ban"])
    async def ban_prefix(self, ctx, user: discord.Member | discord.User, duration: str = "", *, reason: str = ""):
        duration = str(duration).replace(" ", "")

        worked, bantime = wordlike_to_time(duration)
        until = time.time() + bantime if worked and bantime > 0 else -1

        # If parsing failed, push duration back into reason
        if not worked and duration:
            reason = f"{duration} {reason}".strip()

        if reason.lower().startswith("no-appeal") or reason.lower().startswith("no appeal"):
            can_appeal = False
            reason = reason[10:]
        else:
            can_appeal = True

        embed = await ban_main(ctx.author, ctx.guild, user, until, can_appeal, reason)
        
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="ban",
        description="Ban a user with optional duration and reason."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to ban",
        duration="[Optional] Ban duration (e.g. 3d, 2h30m). Leave blank for permanent.",
        reason="[Optional] Reason for the ban",
        can_appeal="[Optional] If the user can (or cant appeal)",
        hide="[Optional] Hide the response from others"
    )
    async def ban_slash(
        self,
        interaction: discord.Interaction,
        user: discord.Member | discord.User,
        duration: str = "",
        reason: str = "",
        can_appeal: bool = True,
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)

        duration = duration.replace(" ", "")
        worked, bantime = wordlike_to_time(duration)
        until = time.time() + bantime if worked and bantime > 0 else -1

        if not worked and duration:
            reason = f"{duration} {reason}".strip()

        embed = await ban_main(interaction.user, interaction.guild, user, until, can_appeal, reason)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Ban(bot))