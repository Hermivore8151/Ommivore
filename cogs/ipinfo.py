import discord
from discord.ext import commands
from discord import app_commands
import random

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.ipinfo import ip_lookup_main

class IpInfo(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    # IP Lookup Commands
    @commands.command(aliases=["ip", "iplookup", "ipinfo"])
    async def ip_lookup_prefix(self, ctx, *, content: str = ""):
        response = await ip_lookup_main(ctx.author, ctx.guild, content)       
        await ctx.reply(embed=response)

    # Slash
    @app_commands.command(
        name="iplookup", 
        description="Looks up an IP, Or provides a random IP if left blank."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        ip="[Optional] The IP address to look up. Leave blank for a random IP.", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def ip_lookup_slash(self, interaction: discord.Interaction, ip: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        response = await ip_lookup_main(interaction.user, interaction.guild, ip)

        await interaction.followup.send(embed=response, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(IpInfo(bot))