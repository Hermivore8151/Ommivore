import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.kick import kick_main

class Kick(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["kick"])
    async def kick_prefix(self, ctx, user: discord.Member, *, reason):
        embed = await kick_main(ctx.author, ctx.guild, user)
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="kick",
        description="Kick a user from a server with an optional reason."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to kick",
        reason="[Optional] Why the user was kicked",
        hide="[Optional] Hide the response from others"
    )
    async def kick_slash(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        reason: str = "No Reason Provided",
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await kick_main(interaction.user, interaction.guild, user, reason)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Kick(bot))