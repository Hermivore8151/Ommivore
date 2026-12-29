"""
Unmute command
"""
from datetime import timedelta
import discord
import logging
import time
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as variables
from libs.database.database import check_state, command_counter, database
from libs.command.helpers import check_action_allowed

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def unmute_main(
    owner: discord.Member,
    server: discord.Guild,
    user: discord.Member
    ):
    """
    Purpose: Unmutes a user in a Discord server
    Params:
        owner: The user object who ran the unmute command
        server: The Discord server
        user: The user to unmute
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)
    start = time.time()

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Unmute", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "unmute")

        await command_counter(owner.id, cmd_id, "unmute", server_id=server_id, value=1)

        # Already banned check
        if allowed:
            if not user.is_timed_out():
                return discord.Embed(title="Unmute", description=f"{user.mention} is already unmuted.", colour=variables.bot_colour,)

        logging.info(f"{owner.name} [{owner.id}] Ran unmute with parameters: [user: {user.name} [{user.id}]], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Unmute", description=response, colour=variables.bot_colour,)

        # Unified permission + hierarchy check
        can_mute, err_msg = await check_action_allowed("mute", owner, user, server) # Uses the samm call as unmute, doesnt really matter
        if not can_mute:
            return discord.Embed(title="Unmute", description=err_msg, colour=variables.bot_colour,)

        # Actually unmute
        try:
            await user.timeout(
                None,
                reason = f"Unmute By Moderator | {hex(owner.id)}"
            )
        except discord.Forbidden:
            return discord.Embed(title="Unmute", description="I could not unmute that user (missing permissions).", colour=variables.bot_colour)
        except discord.HTTPException:
            return discord.Embed(title="Unmute", description="An error occurred while trying to unmute the user.", colour=variables.bot_colour)

        mutes: list = await database("server", "read", "mutes", serverid=server.id)

        # Save unmute to db
        mutes.append({
            "user": user.id,
            "at": time.time(),
            "by": owner.id,
            "type": "unmute"
        })

        await database("server", "WRITE", "mutes", mutes, serverid=server.id)

        logging.info(f"database: {time.time() - start}")

        return discord.Embed(title="Unmute", description=f"{user.name} was unmuted", colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, "mute", False)
        logging.info(f"finished: {time.time() - start}")