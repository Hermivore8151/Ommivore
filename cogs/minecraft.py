import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.minecraft import minecraft_main
import libs.util.variables as helpers

class Minecraft(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["minecraft"])
    async def minecraft_prefix(self, ctx, *, command = ""):
        r = await minecraft_main(ctx.author, ctx.guild, command)
        await ctx.reply(embed=r)

    # Slash
    @app_commands.command(
        name="minecraft", 
        description="Gives information on the minecraft server hosted with this bot"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        command="[Optional][Hermivore] Command to execute on minecraft server", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def minecraft_slash(self, interaction: discord.Interaction, command: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        response = await minecraft_main(interaction.user, interaction.guild, command)

        await interaction.followup.send(embed=response, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Minecraft(bot))