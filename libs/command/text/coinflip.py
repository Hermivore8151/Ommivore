"""
Coinflip command
"""
import discord
import logging
import random
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, command_counter

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def coinflip_main(user: discord.User, server: discord.Guild):
    """
    Purpose: Flips a coin
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
    Returns: Discord embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:

        allowed, response = await check_state(user.id, server_id, "coinflip")
        logging.info(f"{user.name} [{user.id}] Ran coinflip, Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "coinflip", server_id=server_id, value=0) 

        if not allowed:
            text = discord.Embed(title="Coinflip", description=response, color=helpers.bot_colour)
            return text
        
        else:
            result = random.choice(['Heads', 'Tails'])
            text = discord.Embed(title="Coinflip", description=f"The coin landed on {result}", color=helpers.bot_colour)
            text.set_footer(text=f"Owner: {user.name} [{user.id}]")
            logging.debug(f"Coinflip ran by {user.name} [{user.id}] landed on {result}")
            return text
        
    finally:
        await command_counter(user.id, cmd_id, "coinflip", False)