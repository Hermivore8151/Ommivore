import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.server import server_main
import libs.util.variables as helpers

class Refs(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # region Modlogs
    # Prefix
    @commands.command(aliases=["modlogs"])
    async def alias_modlogs(self, ctx, *, value: str = ""):
        r, view = await server_main(ctx.author, ctx.guild, "logs", value)
        await ctx.reply(embed=r, view=view)

    # Slash
    @app_commands.command(
        name="modlogs", 
        description="An alias to the 'server logs' command"
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        hide="[Optional] Should the command be hidden from others?"
    )
    async def alias_modlogs_slash(self, interaction: discord.Interaction, value: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)
        response, view = await server_main(interaction.user, interaction.guild, "logs", value)
        await interaction.followup.send(embed=response, view=view, ephemeral=hide)

    # region Warns
    # Prefix
    @commands.command(aliases=["warns"])
    async def alias_warns(self, ctx, *, value: str = ""):
        r, view = await server_main(ctx.author, ctx.guild, "warns", value)
        await ctx.reply(embed=r, view=view)

    # Slash
    @app_commands.command(
        name="warns", 
        description="An alias to the 'server warns' command"
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        hide="[Optional] Should the command be hidden from others?"
    )
    async def alias_warns_slash(self, interaction: discord.Interaction, value: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)
        response, view = await server_main(interaction.user, interaction.guild, "warns", value)
        await interaction.followup.send(embed=response, view=view, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Refs(bot))