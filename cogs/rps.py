import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.rps import rps_main

class RPS(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    # Rock Paper Scissors
    @commands.command(aliases=["rockpaperscissors", "rps"])
    async def rock_paper_scissors_prefix(self, ctx):

        response, view = await rps_main(ctx.author, ctx.guild)

        await ctx.reply(embed=response, view=view)

    # Slash
    @app_commands.command(
        name="rockpaperscissors", 
        description="Play a game of rock paper scissors against the bot."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(hide="[Optional] Should the command be hidden from others?")
    async def rock_paper_scissors_slash(self, interaction: discord.Interaction, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        response, view = await rps_main(interaction.user, interaction.guild, hide=hide)

        await interaction.followup.send(embed=response, view=view, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(RPS(bot))