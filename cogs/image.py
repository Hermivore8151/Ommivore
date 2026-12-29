import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.image import image_main
import libs.util.variables as helpers

class Image(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["image"])
    async def image_prefix(self, ctx, *, content:str = ""):
        if content == "":
            await ctx.reply(discord.Embed(title="Image", description="Give a text input!"), color=helpers.bot_colour)
            return
        
        bot_message = await ctx.reply(embed=discord.Embed(title="Image", description="Generating...", color=helpers.bot_colour))

        embed, file = await image_main(ctx.author, ctx.guild, content)

        if file:
            await bot_message.edit(embed=embed, attachments=[file])
        else:
            await bot_message.edit(embed=embed)

    # Slash
    @app_commands.command(
        name="image", 
        description="Generates an image"
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        prompt="Prompt for image generation.", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def image_slash(self, interaction: discord.Interaction, prompt: str, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        embed, file = await image_main(interaction.user, interaction.guild, prompt)

        if file:  # Only include attachments if a file exists
            await interaction.followup.send(embed=embed, file=file, ephemeral=hide)
        else:
            await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Image(bot))