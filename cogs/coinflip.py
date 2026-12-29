import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.coinflip import coinflip_main

class CoinFlip(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["coinflip", "cf"])
    async def coinflip_prefix(self, ctx):
        r = await coinflip_main(ctx.author, ctx.guild)

        await ctx.reply(embed=r)

    # Slash
    @app_commands.command(
        name="coinflip", 
        description="Flips a coin."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(hide="[Optional] Should the command be hidden from others?")
    async def coinflip_slash(self, interaction: discord.Interaction, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        r = await coinflip_main(interaction.user, interaction.guild)

        await interaction.followup.send(embed=r, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(CoinFlip(bot))