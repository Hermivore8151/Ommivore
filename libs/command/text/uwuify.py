"""
uwuify command
run uwuify_setup() to setup
"""
import logging
import discord
import asyncio
import uwuipy
import uuid
import sys
import os

sys.path.append(os.getcwd())

# Load database lib
import libs.util.variables as helpers
from libs.database.database import check_state, command_counter # type: ignore

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# Why did i do this....
async def uwuify_main(user: discord.User, server: discord.Guild, text: str, schance:float = 0.1, fchance: float = 0.05, achance: float = 0.075, echance: float = 1.0, power: int = 3, nsfw: bool = False):
    """
    Purpose: 
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        text: Input text to uwuify

        Other:
            schance: Probability of stuttering a word (0 to 1.0), default 0.1.
            fchance: Probability of adding a face (0 to 1.0), default 0.05.
            achance: Probability of adding an action (0 to 1.0), default 0.075.
            echance: Probability of adding exclamations (0 to 1.0), default 1.
            nsfw: Enables more "explicit" actions if set to true; default is false. // will probably be removed completely and its kinda pointless
            power: The uwuification "level" — higher levels lead to more text transformations being done (1 is core uwu, 2 is nyaification, 3 and 4 are just extra). Using a higher level includes the lower levels.

    Returns: Discord embed
    """
    try:
        server_id = server.id
    except:
        server_id = None

    cmd_id = int(uuid.uuid4().int)

    try:
        allowed, response = await check_state(user.id, server_id, "uwuify")

        logging.info(f"{user.name} [{user.id}] Ran uwuify with the parameters: [text: {text}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "uwuify", server_id=server_id)

        if not allowed:
            text = discord.Embed(title="Uwuify", description=response, color=helpers.bot_colour)
            return text

        uwu = uwuipy.Uwuipy(None, schance, fchance, achance, echance, nsfw, power)
        text_new = await asyncio.to_thread(uwu.uwuify, text)

        embed = discord.Embed(title="Uwuify", description=text_new, color=helpers.bot_colour)
        embed.set_footer(text=f"Text: {text} | Owner: {user.name} [{user.id}]")

        return embed
    finally:
        await command_counter(user.id, cmd_id, "uwuify", False)