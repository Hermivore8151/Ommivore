import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.mute import mute_main
from libs.util.utils import wordlike_to_time

class Mute(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["mute"])
    async def mute_prefix(self, ctx, user: discord.Member, duration: str = "14d", *, reason: str = "No Reason Provided"):
        duration = str(duration).replace(" ", "")

        # Max duration: 14 days
        maxtime = 60 * 60 * 24 * 14

        worked, mutetime = wordlike_to_time(duration)
        mutetime = mutetime if worked else maxtime
        mutetime = max(0, min(mutetime, maxtime))  # clamp to [0, 14d]

        until = round(time.time() + mutetime)

        # If parsing failed, push duration back into reason
        if not worked and duration:
            reason = f"{duration} {reason}".strip()

        if reason != "No Reason Provided" and reason.endswith("No Reason Provided"):
            reason = reason.removesuffix("No Reason Provided")

        embed = await mute_main(ctx.author, ctx.guild, user, until, reason)

        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="mute",
        description="Mute a user with optional duration and reason."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to mute",
        duration="[Optional] Mute duration (e.g. 3d, 2h30m). Leave blank for 14 days (max).",
        reason="[Optional] Reason for the mute",
        hide="[Optional] Hide the response from others"
    )
    async def mute_slash(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        duration: str = "14d",
        reason: str = "No Reason Provided",
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)

        duration = duration.replace(" ", "")
        worked, mutetime = wordlike_to_time(duration)
        until = round(min(max(time.time() + mutetime if worked else int(60*60*24*14), 0), 60*60*24*14) + time.time())

        if not worked and duration:
            reason = f"{duration} {reason}".strip()

        embed = await mute_main(interaction.user, interaction.guild, user, until, reason)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Mute(bot))