"""
Kick command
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

async def kick_main(
    owner: discord.Member,
    server: discord.Guild,
    user: discord.Member,
    reason: str = "No Reason Provided",
    op: str = "kick"
    ):
    """
    Purpose: Kicks/softbans a user from a Discord server
    Params:
        owner: The user object who ran the kick command
        server: The Discord server
        user: The user to kick/softban
        reason: The reason they were kicked
        op: If it should 'kick', or if it should 'softban'
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)

    if op not in ["kick", "softban"]:
        raise TypeError("Invalid Operation")

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title=op.title(), description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, op)
        await command_counter(owner.id, cmd_id, op, server_id=server_id, value=1)

        logging.info(f"{owner.name} [{owner.id}] Ran {op} with parameters: [user: {user.name} [{user.id}]][reason: {reason}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title=op.title(), description=response, colour=variables.bot_colour,)

        # Unified permission + hierarchy check
        can_kick, err_msg = await check_action_allowed("kick", owner, user, server) # Essentially its a kick, share its privledges
        if not can_kick:
            return discord.Embed(title=op.title(), description=err_msg, colour=variables.bot_colour,)

        # DM the user before kicking
        try:
            message = await user.send(embed=discord.Embed(title=op.title(), description=f"You were {op.title() + ('ed' if op == 'kick' else 'ned')} from `{server.name}` for `{reason}`", colour=variables.bot_colour))
        except discord.HTTPException:
            pass  # ignore if DMs are closed

        # Actually kick
        try:
            if op == "kick":
                await user.kick(reason=f"{reason} | {hex(owner.id)}")
            elif op == "softban":
                await server.ban(discord.Object(id=user.id), delete_message_days=7, reason=reason)
                await server.unban(user=user)
                pass
        except discord.Forbidden:
            await message.delete()
            return discord.Embed(title=op.title(), description=f"I could not {op} that user (missing permissions).", colour=variables.bot_colour)
        except discord.HTTPException:
            await message.delete()
            return discord.Embed(title=op.title(), description=f"An error occurred while trying to {op} the user.", colour=variables.bot_colour)

        kicks: list = await database("server", "read", "kicks", serverid=server_id)

        # Save ban to db
        kicks.append({
            "user": user.id,
            "at": time.time(),
            "by": owner.id,
            "reason": reason,
            "type": op
        })

        await database("server", "WRITE", "kicks", kicks, serverid=server.id)

        return discord.Embed(title=op.title(), description=(f"{user.name} was {op.title() + ('ed' if op == 'kick' else 'ned')} for `{reason}`."), colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, op, False)