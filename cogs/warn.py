import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.warn import warn_main

class Warn(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["warn"])
    async def warn_prefix(self, ctx, user: discord.Member | discord.User, *, reason):
        embed = await warn_main(ctx.author, ctx.guild, user, reason)
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="warn",
        description="Warn a user with a reasno."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to warn",
        reason="The reason for warning",
        hide="[Optional] Hide the response from others"
    )
    async def warn_slash(
        self,
        interaction: discord.Interaction,
        user: discord.Member | discord.User,
        reason: str,
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await warn_main(interaction.user, interaction.guild, user, reason)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Warn(bot))