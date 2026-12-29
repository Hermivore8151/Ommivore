"""
Delwarn command
"""
import discord
import logging
import time
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as variables
from libs.database.database import check_state, command_counter, database
from libs.command.helpers import permission

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def delwarn_main(
    owner: discord.Member | discord.User,
    server: discord.Guild,
    id: int
    ):
    """
    Purpose: Removes a warn from a user in a discord server
    Params:
        owner: The user object who ran the delwarn command
        server: The Discord server
        id: The ID of the warn to delete
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        id = int(id)
    except ValueError:
        return discord.Embed(title="Delwarn", description="Provide an ID to delete", colour=variables.bot_colour)

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Delwarn", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "delwarn")
        await command_counter(owner.id, cmd_id, "delwarn", server_id=server_id, value=1)

        logging.info(f"{owner.name} [{owner.id}] Ran delwarn with parameters: [id: {id}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Delwarn", description=response, colour=variables.bot_colour,)

        # check if theyre a moderator in any way
        dat = await permission(owner)
        if not dat["moderator"]:
            return discord.Embed(title="Delwarn", description="You do not have permissions to remove warns!", colour=variables.bot_colour)

        warns: list = await database("server", "read", "warns", serverid=server_id)

        worked = False
        for pos, warn in enumerate(warns): # using get since this system has been updated since
            if warn.get("id", 0) == id and warn.get("type", "") == "warn" and warn.get("active", False) == True:
                warns[pos]["active"] = False
                user_id = warns[pos]["user"]
                reason = warns[pos]["reason"]
                worked = True
                break
        
        if not worked:
            return discord.Embed(title="Delwarn", description=f"No warn with id `{id}` was found", colour=variables.bot_colour)

        # Save delwarn to db
        warns.append({
            "user": user_id,
            "at": time.time(),
            "by": owner.id,
            "id": id,
            "type": "delwarn"
        })

        user = await variables.bot.fetch_user(user_id)

        await database("server", "WRITE", "warns", warns, serverid=server_id)

        return discord.Embed(title="Delwarn", description=(f"Removed warn `{id}` for `{reason}` from `{user.name}`."), colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, "delwarn", False)