import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.uwuify import uwuify_main
import libs.util.variables as helpers

class Uwuify(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["uwuify"])
    async def uwuify_prefix(self, ctx, *, content:str = ""):
        embed = discord.Embed(title="Uwuify", description="Processing...", color=helpers.bot_colour)
        bot_message = await ctx.reply(embed=embed)

        embed = await uwuify_main(ctx.author, ctx.guild, content)
        await bot_message.edit(embed=embed)

    # Slash
    @app_commands.command(
        name="uwuify", 
        description="Uwuify text."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        text="Text to uwuify", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def uwuify_slash(self, interaction: discord.Interaction, text: str, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)
        response = await uwuify_main(interaction.user, interaction.guild, text)       
        await interaction.followup.send(embed=response, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Uwuify(bot))