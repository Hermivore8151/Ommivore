import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.sleep import sleep_main

class Sleep(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["sleep"])
    async def sleep_prefix(self, ctx):
        embed, view = await sleep_main(ctx.author, ctx.guild, hide=False)
        await ctx.reply(embed=embed, view=view)

    # Slash
    @app_commands.command(
        name="sleep", 
        description="Mutes you for the duration you select, so you actually go to sleep."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(hide="[Optional] Should the command be hidden from others?")
    async def spin_slash(self, interaction: discord.Interaction, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        embed, view = await sleep_main(interaction.user, interaction.guild, hide=hide)

        await interaction.followup.send(embed=embed, view=view, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Sleep(bot))