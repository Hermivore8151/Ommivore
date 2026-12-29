"""
Mute command
"""
from datetime import timedelta
import discord
import logging
import asyncio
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

async def mute_main(
    owner: discord.Member,
    server: discord.Guild,
    user: discord.Member,
    until: int | float,
    reason: str = "None Provided"
    ):
    """
    Purpose: Mutes a user in a Discord server
    Params:
        owner: The user object who ran the mute command
        server: The Discord server
        user: The user to mute
        until: The UNIX timestamp they are muted until
        reason: The reason they are muted
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)
    logging.info(f"recieved {until}")

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Mute", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "mute")

        await command_counter(owner.id, cmd_id, "mute", server_id=server_id, value=1)

        # Already banned check
        if allowed:
            if user.is_timed_out():
                return discord.Embed(title="Mute", description=f"{user.mention} is already muted.", colour=variables.bot_colour,)

        logging.info(f"{owner.name} [{owner.id}] Ran mute with parameters: [user: {user.name} [{user.id}]][until: {until}][reason: {reason}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Mute", description=response, colour=variables.bot_colour,)

        # Unified permission + hierarchy check
        can_mute, err_msg = await check_action_allowed("mute", owner, user, server)
        if not can_mute:
            return discord.Embed(title="Mute", description=err_msg, colour=variables.bot_colour,)

        # DM the user before banning
        async def send_dm():
            try:
                dm_message = f"You were muted in `{server.name}` for `{reason}`"
                if until > 0:
                    dm_message += f"\nThe mute expires at <t:{round(until)}>"
                message = await user.send(embed=discord.Embed(title="Mute", description=dm_message, colour=variables.bot_colour))
            except discord.HTTPException:
                pass  # ignore if DMs are closed
        
        asyncio.create_task(send_dm())

        # Actually mute
        try:
            timeout_duration = timedelta(seconds=max(0, round(until - time.time())))
            await user.timeout(
                timeout_duration, 
                reason=f"{reason} | {hex(owner.id)}"
            )
        except discord.Forbidden:
            return discord.Embed(title="Mute", description="I could not mute that user (missing permissions).", colour=variables.bot_colour)
        except discord.HTTPException:
            return discord.Embed(title="Mute", description="An error occurred while trying to mute the user.", colour=variables.bot_colour)

        mutes: list = await database("server", "read", "mutes", serverid=server.id)

        # Save ban to db
        mutes.append({
            "user": user.id,
            "at": time.time(),
            "until": until if until > 0 else 0,
            "by": owner.id,
            "reason": reason,
            "type": "mute"
        })

        await database("server", "WRITE", "mutes", mutes, serverid=server.id)

        return discord.Embed(
            title="Mute",
            description=(f"{user.name} was muted for `{reason}`." + (f"\nThe mute expires: <t:{round(until)}>" if until > 0 else "")),
            colour=variables.bot_colour
            )

    finally:
        await command_counter(owner.id, cmd_id, "mute", False)