"""
textart command
run textart_setup() to setup
"""
import logging
import discord
import math
import uuid
import art
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter, database
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def textart_main(user: discord.User, server: discord.Guild, text: str, font: str, segment_length: int = 5):
    """
    Purpose: Creates textart from the provided text and font
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        text: Text to process
        font: Font to use
        segment_length: How the embed is split up (character per section)
    Returns: Discord embed
    """
    try:
        server_id = server.id
    except:
        server_id = None

    cmd_id = int(uuid.uuid4().int)

    try:
        allowed, response = await check_state(user.id, server_id, "textart")

        logging.info(f"{user.name} [{user.id}] Ran textart with the parameters: [font: {font}][text: {text}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "textart", server_id=server_id)

        if not allowed:
            response = discord.Embed(title="TextArt", description=response, color=helpers.bot_colour)
            return response

        if text == "":
            response = discord.Embed(title="TextArt", description="Give a text input!", color=helpers.bot_colour)
            return response
        
        o_text = text
        
        if len(text) > 20:
            if not await database(user.id, "read", "admin"):
                response = discord.Embed(title="TextArt", description="Please keep the string under 20 chars!", color=helpers.bot_colour)
                return response

        segment_length = 6

        message = art.text2art(text[:segment_length], font=font)
        embed = discord.Embed(title="TextArt", description=f"```{message}```", color=helpers.bot_colour)

        text = text[segment_length:]

        if len(text) > 0:
            for obj in range(0, (math.ceil(len(text)//segment_length))+1):
                message = art.text2art(text[obj*segment_length:(obj*segment_length)+segment_length], font=font)
                embed.add_field(name="\u200b", value=f"```{message}```", inline=False)
        embed.set_footer(text=f"Font: {font} | Text: {o_text} | Owner: {user.name} [{user.id}]")
        return embed
    finally:
        await command_counter(user.id, cmd_id, "textart", False)