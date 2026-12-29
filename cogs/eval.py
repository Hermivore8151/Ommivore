import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.eval import eval_main
import libs.util.variables as helpers

class Eval(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["eval", "evaluate"])
    async def eval_prefix(self, ctx, *, code: str = ""):
        bot_message = await ctx.reply(embed=discord.Embed(title="Evaluate", description="Processing...", color=helpers.bot_colour))

        text = await eval_main(ctx.author, ctx.guild, code)

        await bot_message.edit(embed=text)

    # Slash
    @app_commands.command(
        name="evaluate", 
        description="Runs the provided python code"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        code="The code to run (Python Only)", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def eval_slash(self, interaction: discord.Interaction, code: str, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        r = await eval_main(interaction.user, interaction.guild, code)

        await interaction.followup.send(embed=r, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Eval(bot))