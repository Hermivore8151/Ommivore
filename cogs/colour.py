import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.colour import colour_main
import libs.util.variables as helpers

class Colour(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["colour", "color"])
    async def colour_prefix(self, ctx, *, content:str = ""):
        bot_message = await ctx.reply(embed=discord.Embed(title="Colour", description="Searching the rainbow...", color=helpers.bot_colour))

        embed, file = await colour_main(ctx.author, ctx.guild, content)

        if file:
            await bot_message.edit(embed=embed, attachments=[file])
        else:
            await bot_message.edit(embed=embed)

    # Slash
    @app_commands.command(
        name="colour", 
        description="Displays a colour"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        colour="The colour to display, Supports HEX, HSV and RGB",
        hide="[Optional] Should the command be hidden from others?"
    )
    async def colour_slash(self, interaction: discord.Interaction, colour: str, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        r, file = await colour_main(interaction.user, interaction.guild, colour)

        if file:
            await interaction.followup.send(embed=r, attachments=[file], ephemeral=hide)
        else:
            await interaction.followup.send(embed=r, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Colour(bot))