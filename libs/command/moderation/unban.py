"""
Unban command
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
from libs.command.helpers import check_action_allowed

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def unban_main(
    owner: discord.Member | discord.User,
    server: discord.Guild,
    user: discord.User,
    ):
    """
    Purpose: Bans a user from a Discord server
    Params:
        owner: The user object who ran the unban command
        server: The Discord server
        user: The user to unban
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Unban", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "unban")
        await command_counter(owner.id, cmd_id, "unban", server_id=server_id, value=1)

        # Already banned check
        if allowed:
            try:
                await server.fetch_ban(user=user)
            except discord.NotFound:
                return discord.Embed(title="Unban", description=f"{user.mention} is not banned.", colour=variables.bot_colour)

        logging.info(f"{owner.name} [{owner.id}] Ran unban with parameters: [user: {user.name} [{user.id}]], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Unban", description=response, colour=variables.bot_colour,)

        # Unified permission + hierarchy check
        can_ban, err_msg = await check_action_allowed("ban", owner, user, server)
        if not can_ban:
            return discord.Embed(title="Unban", description=err_msg, colour=variables.bot_colour,)

        # Unban
        try:
            await server.unban(
                user=user,
                reason=f"Unban By Moderator | {hex(owner.id)}"
            )
        except discord.Forbidden:
            return discord.Embed(title="Unban", description="I could not unban that user (missing permissions).", colour=variables.bot_colour)
        except discord.HTTPException:
            return discord.Embed(title="Unban", description="An error occurred while trying to unban the user.", colour=variables.bot_colour)

        bans: list = await database("server", "READ", "bans", serverid=server.id)

        # Save ban to db
        bans.append({
            "user": user.id,
            "at": time.time(),
            "by": owner.id,
            "type": "unban",
        })

        # Wipe existing records
        for ban in bans:
            if ban["user"] == user.id and ban["type"] == "ban":
                pos = bans.index(ban)
                ban["active"] = False
                bans[pos] = ban

        await database("server", "WRITE", "bans", bans, serverid=server.id)

        return discord.Embed(title="Ban", description=f"{user.name} was unbanned", colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, "ban", False)