import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.user import user_main

class User(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["user"])
    async def user_prefix(self, ctx, command: str = "", val1: str = "", val2: str = "", val3: str = ""):
        response = await user_main(ctx.author, ctx.guild, command, val1, val2, val3)
        await ctx.reply(embed=response)

    # Slash
    @app_commands.command(
        name="user", 
        description="User Config command."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        command="Command to execute",
        val1="Input Value 1",
        val2="Input Value 2",
        val3="Input Value 3",
        hide="[Optional] Should the command be hidden from others?"
    )
    @app_commands.choices(command=[
        app_commands.Choice(name="AI", value="ai"),
        app_commands.Choice(name="Queue", value="queue")
    ])
    async def user_slash(self, interaction: discord.Interaction, command: str = "", val1: str = "", val2: str = "", val3: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)
        response = await user_main(interaction.user, interaction.guild, command, val1, val2, val3)
        await interaction.followup.send(embed=response, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(User(bot))