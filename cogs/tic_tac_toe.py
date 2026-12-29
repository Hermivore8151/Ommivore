import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.tic_tac_toe import tic_tac_toe_main

class TicTacToe(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["ttt", "tictactoe"])
    async def tic_tac_toe_prefix(self, ctx, opponent: discord.User = None):
        response, view = await tic_tac_toe_main(ctx.author, ctx.guild, opponent)

        await ctx.reply(embed=response, view=view)

    # Slash
    @app_commands.command(
        name="tictactoe", 
        description="Challenge someone to a game of tic tac toe"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        opponent="The person you want to challenge. Mention the bot to challenge the bot.", 
        hide="[Optional] Should the command be hidden"
    )
    async def tic_tac_toe_slash(self, interaction: discord.Interaction, opponent: discord.User, hide: bool = False):
        response, view = await tic_tac_toe_main(interaction.user, interaction.guild, opponent)
        await interaction.followup.send(embed=response, view=view, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(TicTacToe(bot))