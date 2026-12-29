"""
Text to speech command
"""

from discord import FFmpegPCMAudio
from typing import Tuple
import logging
import discord
import asyncio
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import command_counter, check_state, database
from libs.util.utils import sanitise_repetition
from libs.command.helpers import channel_state
from libs.util.ai import async_generate_tts
import libs.util.variables as variables

playing_tts: dict[int, asyncio.Lock] = {} # Lock for allowing one current tts per guild, didnt bother with a setup since its one var

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################
async def tts_main(
    user: discord.User, 
    server: discord.Guild, 
    voice_client: discord.VoiceClient, 
    text: str
    ) -> Tuple[bool, discord.Embed | None]:
    """
    Purpose: Joins the users voice and runs the text to speech
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        voice_client: The voice client for running voices in
        text: The text to read aloud in the vc
    Returns: Boolean identifying sucess + Discord embed on fail(otherwise none)
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None # Should never hit this case, a guild/server should always be provided
        raise TypeError

    try:
        allowed, response = await check_state(user.id, server_id, "tts")

        admin = await database(user.id, "READ", "admin")
    
        if not admin:
            text = text[:300]
        
        if not admin > 2:
            text = await asyncio.to_thread(sanitise_repetition, text)

        logging.info(f"{user.name} [{user.id}] Ran text to speech with the parameters: [text: {text}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "tts", server_id=server_id, value=3) 

        if not allowed:
            embed = discord.Embed(title="TTS", description=response, color=variables.bot_colour)
            return False, embed


        buffer = await async_generate_tts(f"{user.display_name} Said: {text}.") # Add a full stop to prevent the great growling incident of 2025

        if server_id not in playing_tts:
            playing_tts[server_id] = asyncio.Lock()
        
        async with playing_tts[server_id]:
            try:
                voice_client.play(FFmpegPCMAudio(buffer, pipe=True))
                
                # Wait until the TTS finishes
                while voice_client.is_playing():
                    await asyncio.sleep(0.1)
                
                return True, None
            except Exception as e:
                embed = discord.Embed(title="TTS", description=f"Playback error: {e}")
                return False, embed

    finally:
        await command_counter(user.id, cmd_id, "tts", False)