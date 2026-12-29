"""
Ban command
"""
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

async def ban_main(
    owner: discord.Member,
    server: discord.Guild,
    user: discord.Member | discord.User,
    until: int | float = -1,
    can_appeal: bool = True,
    reason: str = "None Provided"
    ):
    """
    Purpose: Bans a user from a Discord server
    Params:
        owner: The user object who ran the ban command
        server: The Discord server
        user: The user to ban
        until: The UNIX timestamp they are banned until (-1 means forever)
        can_appeal: If the user can appeal the ban
        reason: The reason they are banned
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)
    start = time.time()

    # region TEMPORARY PATCH
    if str(server.id) == "1345448849539338363":
        reason += "`\n[Appeal server](https://discord.gg/xZWNCP97f6)"

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Ban", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "ban")
        await command_counter(owner.id, cmd_id, "ban", server_id=server_id, value=1)

        # Already banned check
        if allowed:
            try:
                await server.fetch_ban(user=user)
                return discord.Embed(title="Ban", description=f"{user.mention} is already banned.", colour=variables.bot_colour,)
            except discord.NotFound:
                pass

        logging.info(f"{owner.name} [{owner.id}] Ran ban with parameters: [user: {user.name} [{user.id}]][until: {until}][reason: {reason}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Ban", description=response, colour=variables.bot_colour,)

        # Unified permission + hierarchy check
        can_ban, err_msg = await check_action_allowed("ban", owner, user, server)
        if not can_ban:
            return discord.Embed(title="Ban", description=err_msg, colour=variables.bot_colour,)

        async def send_dm():
            try:
                dm_message = f"You were banned from `{server.name}` for `{reason}`"
                if until > 0:
                    dm_message += f"\nThe ban expires at <t:{round(until)}>"
                dm_message += f"\nThe ban is {'appealable' if can_appeal else 'not appealable'}."

                # Note: We don't await here — just schedule it
                await user.send(embed=discord.Embed(
                    title="Ban",
                    description=dm_message,
                    colour=variables.bot_colour
                ))
            except discord.HTTPException:
                pass  # ignore if DMs are closed

        asyncio.create_task(send_dm())

        # Actually ban
        try:
            if isinstance(user, discord.Member):
                addon_data = (f" | {hex(until)}" if until > 0 else "") + (f" | {hex(owner.id)}")
                await user.ban(delete_message_days=0, reason=f"{reason}{addon_data}")
            else:
                # User is not in guild, ban by ID
                await server.ban(discord.Object(id=user.id), delete_message_days=0, reason=reason)
        except discord.Forbidden:
            return discord.Embed(title="Ban", description="I could not ban that user (missing permissions).", colour=variables.bot_colour)
        except discord.HTTPException:
            return discord.Embed(title="Ban", description="An error occurred while trying to ban the user.", colour=variables.bot_colour)

        bans: list = await database("server", "READ", "bans", serverid=server.id)

        # Save ban to db
        bans.append({
            "user": user.id,
            "at": time.time(),
            "until": until if until > 0 else -1,
            "by": owner.id,
            "reason": reason,
            "can_appeal": can_appeal,
            "type": "ban",
            "active": True
        })

        await database("server", "WRITE", "bans", bans, serverid=server.id)

        return discord.Embed(
            title="Ban",
            description=(f"{user.name} was banned for `{reason}`." + (f"\nThe ban expires: <t:{round(until)}>" if until > 0 else "")),
            colour=variables.bot_colour
            )

    finally:
        await command_counter(owner.id, cmd_id, "ban", False)