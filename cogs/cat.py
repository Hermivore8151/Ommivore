import discord
from discord.ext import commands
from discord import app_commands
import random

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.cat import cat_main

class Cat(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["cat"])
    async def cat_prefix(self, ctx, *, text:str = ""):
        if text.upper().startswith("HTTP"):
            provider = "HTTP"
            text = text[4:]
        elif text.upper().startswith("CATAAS"):
            provider = "CATAAS"
            text = text[6:]
        elif text.upper().startswith("THECATAPI"):
            provider = "THECATAPI"
            text = text[9:]
        else:
            provider = random.choice(["CATAAS", "THECATAPI", "HTTP"])

        r = await cat_main(ctx.author, ctx.guild, provider, text)

        await ctx.reply(embed=r)

    # Slash
    @app_commands.command(
        name="cat", 
        description="Provides a cat."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        text="[Optional] What should the image be captioned with (CATAAS ONLY)", 
        provider="[Optional] What API should be used to search? ", 
        hide="[Optional] Should the command be hidden from others?"
    )
    @app_commands.choices(provider=[
        app_commands.Choice(name="CATAAS (Cats as a service)", value="CATAAS"),
        app_commands.Choice(name="THECATAPI", value="THECATAPI"),
        app_commands.Choice(name="httpcat", value="HTTP")
    ])
    async def cat_slash(self, interaction: discord.Interaction, text: str = "", provider: str = "", hide: bool = False):
        if not provider:
            random.choice(["CATAAS", "THECATAPI", "HTTP"])

        await interaction.response.defer(ephemeral=hide)

        r = await cat_main(interaction.user, interaction.guild, provider, text)

        await interaction.followup.send(embed=r, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Cat(bot))