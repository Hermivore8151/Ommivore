import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.helpers import all_command_names
from libs.command.text.help import help_main

class Help(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["help"])
    async def help_prefix(self, ctx, *, arg:str = ""):
        text, view = await help_main(ctx.author, ctx.guild, arg)

        await ctx.reply(embed=text, view=view)

    # Slash
    command_names = all_command_names()
    command_names.remove("all")
    command = []
    for name in command_names:
        command.append(app_commands.Choice(name = name.title(), value = name))

    @app_commands.command(
        name="help", 
        description="Gives information about the bot."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        command="[Optional] The command to give information about.", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def help(self, interaction: discord.Interaction, command: str = "", hide: bool = True):
        await interaction.response.defer(ephemeral=hide)

        response, view = await help_main(interaction.user, interaction.guild, command)

        await interaction.followup.send(embed=response, ephemeral=hide, view=view)

async def setup(bot: commands.Bot):
    await bot.add_cog(Help(bot))
