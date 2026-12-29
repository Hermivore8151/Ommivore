import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.unmute import unmute_main

class Unmute(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["unmute"])
    async def unmute_prefix(self, ctx, user: discord.Member):
        embed = await unmute_main(ctx.author, ctx.guild, user)
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="unmute",
        description="Unmute a muted user."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        user="The user to unmute",
        hide="[Optional] Hide the response from others"
    )
    async def unmute_slash(
        self,
        interaction: discord.Interaction,
        user: discord.Member,
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await unmute_main(interaction.user, interaction.guild, user)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Unmute(bot))