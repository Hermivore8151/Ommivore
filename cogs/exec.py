from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.exec import exec_main

class Exec(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["exec", "execute"])
    async def exec_prefix(self, ctx, *, code: str):
        embed = await exec_main(ctx.author, code, ctx=ctx)
        await ctx.reply(embed=embed)

    # Slash
    @app_commands.command(
        name="execute", 
        description="[ADMIN ONLY] Executes the provided code in the bot namespace"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        code="The code to run (Python Only)", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def exec_slash(self, interaction, code: str, hide: bool = True):
        await interaction.response.defer(ephemeral=hide)
        embed = await exec_main(interaction.user, code, ctx=interaction)
        await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Exec(bot))