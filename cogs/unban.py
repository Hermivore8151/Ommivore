import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.unban import unban_main

class Unban(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["unban"])
    async def unban_prefix(self, ctx, user: discord.User):
        embed = await unban_main(ctx.author, ctx.guild, user)
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="unban",
        description="Unbans a banned user."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to unban",
        hide="[Optional] Hide the response from others"
    )
    async def unban_slash(
        self,
        interaction: discord.Interaction,
        user: discord.User,
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await unban_main(interaction.user, interaction.guild, user)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Unban(bot))