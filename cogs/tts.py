from discord.ext import commands
from discord import app_commands
import discord
import logging

import os
import sys
sys.path.append(os.getcwd())

from libs.command.helpers import join_channel
from libs.command.voice.tts import tts_main
import libs.util.variables as variables

class TTS(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["tts", "texttospeech"])
    async def tts_prefix(self, ctx, *, text: str):
        await ctx.reply("Please use the alpha bot for tts, prefix remains the same (`'tts [text]`)")
        return
        voice_client = await join_channel(ctx)
        if not voice_client:
            embed = discord.Embed(title="TTS", description="You are not in a voice channel I can join.", colour=variables.bot_colour)
            await ctx.reply(embed=embed)
            return
        
        await ctx.message.add_reaction("🕑")
        
        try:
            resp, embed = await tts_main(ctx.author, ctx.guild, voice_client, text)

            if resp:
                await ctx.message.clear_reactions()
                await ctx.message.add_reaction("✅")
            else:
                await ctx.reply(embed=embed)
                await ctx.message.add_reaction("❌")
        except:
            await ctx.message.add_reaction("❌")

    # Slash
    @app_commands.command(
        name="texttospeech", 
        description="Joins your channel and reads the text aloud"
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(text="The text to speak aloud", hide="[Optional] Should the command be hidden from others?")
    async def tts_slash(self, interaction: discord.Interaction, text: str, hide: bool = True):
        await interaction.response.defer(ephemeral=hide)

        voice_client = await join_channel(interaction)

        if not voice_client:
            embed = discord.Embed(title="TTS", description="You are not in a voice channel I can join.", colour=variables.bot_colour)
            interaction.followup.send(embed=embed, ephemeral=hide)
            return
        
        try:
            resp, embed = await tts_main(interaction.user, interaction.guild, voice_client, text)
        except:
            resp = False
            embed = None

        if resp:
            embed = discord.Embed(title="TTS", description="Success.", colour=variables.bot_colour)
            await interaction.followup.send(embed=embed, ephemeral=hide)
        else:
            embed = discord.Embed(title="TTS", description="Text To Speech failed, retry again with a shorter or different message.", colour=variables.bot_colour)
            await interaction.followup.send(embed=embed, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(TTS(bot))