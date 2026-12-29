import discord
from discord.ext import commands
from discord import app_commands
import asyncio

import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.purge import purge_main

class Purge(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["purge"])
    async def purge_prefix(self, ctx, amount: int, user: discord.Member | discord.User = None):
        amount += 1 # Account for purge message
        embed = await purge_main(ctx.author, ctx.guild, ctx.channel, ctx.message, amount, user)
        out = await ctx.reply(embed=embed)
        await asyncio.sleep(5)
        await out.delete()
        await ctx.message.delete()

    # Slash command
    @app_commands.command(
        name="purge",
        description="Purge X amount of messages"
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        amount="How many messages to purge",
        user="[Optional] The user to warn",
        hide="[Optional] Hide the response from others - Setting this to false WILL cause the purge to delete its own response message."
    )
    async def purge_slash(
        self,
        interaction: discord.Interaction,
        amount: int,
        user: discord.Member | discord.User = None,
        hide: bool = True
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await purge_main(interaction.user, interaction.guild, interaction.channel, interaction.message, amount, user)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Purge(bot))