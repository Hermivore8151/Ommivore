import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.info import info_main
import libs.util.variables as helpers

class Info(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["info"])
    async def info_prefix(self, ctx, user: discord.User = None):
        embed = discord.Embed(title="Info", description="Gathering Information..", color=helpers.bot_colour)

        bot_message = await ctx.reply(embed=embed)

        if user == None:
            user = ctx.author
        
        response = await info_main(ctx.author, ctx.guild, user, helpers.start_time)

        await bot_message.edit(embed=response)

    # Slash
    @app_commands.command(
        name="info", 
        description="Gives information about the bots server, the bot, and you"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        user="Who to get the stats for", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def info_slash(self, interaction: discord.Interaction, user: discord.User = None, hide: bool = True):
        await interaction.response.defer(ephemeral=hide)

        if user == None:
            user = interaction.user
        
        response = await info_main(interaction.user, interaction.guild, user, helpers.start_time)

        await interaction.followup.send(embed=response, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Info(bot))