import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.eight_ball import eight_ball_main

class EightBall(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["8ball", "eightball"])
    async def eight_ball_prefix(self, ctx, *, content: str = ""):
        text = await eight_ball_main(ctx.author, ctx.guild, content)

        await ctx.reply(embed=text)

    # Slash
    @app_commands.command(
        name="8ball", 
        description="Ask 8ball a question."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        question="[Optional] What you are asking 8ball.", 
        hide="[Optional] Should the command be hidden from others?")
    async def eight_ball_slash(self, interaction: discord.Interaction, question: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        text = await eight_ball_main(interaction.user, interaction.guild, question)

        await interaction.followup.send(embed=text, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(EightBall(bot))
