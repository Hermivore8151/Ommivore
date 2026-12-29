import discord
from discord.ext import commands
from discord import app_commands
import time
import os
import sys

sys.path.append(os.getcwd())

from libs.command.moderation.delwarn import delwarn_main

class Delwarn(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["delwarn", "deletewarn", "unwarn"])
    async def delwarn_prefix(self, ctx, id: int):
        embed = await delwarn_main(ctx.author, ctx.guild, id)
        await ctx.reply(embed=embed)

    # Slash command
    @app_commands.command(
        name="delwarn",
        description="Removes a warn from a user."
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        id="The ID of the warn to delete",
        hide="[Optional] Hide the response from others"
    )
    async def delwarn_slash(
        self,
        interaction: discord.Interaction,
        id: int,
        hide: bool = False
    ):
        await interaction.response.defer(ephemeral=hide)
        embed = await delwarn_main(interaction.user, interaction.guild, id)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Delwarn(bot))