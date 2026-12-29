"""
Warn command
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

async def warn_main(
    owner: discord.Member,
    server: discord.Guild,
    user: discord.Member | discord.User,
    reason: str = "No Reason Provided"
    ):
    """
    Purpose: Warns a user in a discord server
    Params:
        owner: The user object who ran the warn command
        server: The Discord server
        user: The user to warn
        reason: The reason they were warned
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Warn", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "warn")
        await command_counter(owner.id, cmd_id, "warn", server_id=server_id, value=1)

        logging.info(f"{owner.name} [{owner.id}] Ran warn with parameters: [user: {user.name} [{user.id}]][reason: {reason}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Warn", description=response, colour=variables.bot_colour,)

        # check if theyre a moderator in any way
        dat = await permission(owner)
        if not dat["moderator"]:
            return discord.Embed(title="Warn", description="You do not have permissions to warn!", colour=variables.bot_colour,)

        # DM the user before kicking
        try:
            await user.send(embed=discord.Embed(title="Warn", description=f"You were warned in `{server.name}` for `{reason}`", colour=variables.bot_colour))
        except discord.HTTPException:
            pass  # ignore if DMs are closed

        warns: list = await database("server", "read", "warns", serverid=server_id)

        # Save ban to db
        warns.append({
            "user": user.id,
            "at": time.time(),
            "by": owner.id,
            "reason": reason,
            "active": True,
            "type": "warn",
            "id": len(warns) + 1
        })

        await database("server", "WRITE", "warns", warns, serverid=server.id)

        return discord.Embed(title="Warn", description=(f"{user.name} was warned for `{reason}`."), colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, "warn", False)