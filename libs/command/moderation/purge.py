"""
Purge command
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

async def purge_main(
    owner: discord.Member,
    server: discord.Guild,
    channel: discord.TextChannel,
    message: discord.Message,
    amount: int,
    user: discord.Member | discord.User = None
    ):
    """
    Purpose: Warns a user in a discord server
    Params:
        owner: The user object who ran the warn command
        server: The Discord server
        channel: The discord channel to purge in
        message: The invocation message
        amount: The amount of messages to purge
        user: The user to purge messages from
    Returns:
        discord.Embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        user_name = user.name
        user_id = user.id
    except:
        user_name = None
        user_id = None
    
    try:
        message_id = message.id
    except:
        message_id = -1

    try:
        if not isinstance(server, discord.Guild):
            return discord.Embed(title="Purge", description="Run me in a server", colour=variables.bot_colour,)

        server_id = server.id
        allowed, response = await check_state(owner.id, server_id, "purge")
        await command_counter(owner.id, cmd_id, "purge", server_id=server_id, value=1)

        logging.info(f"{owner.name} [{owner.id}] Ran purge with parameters: [amount: {amount}][user: {user_name} [{user_id}]], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="Purge", description=response, colour=variables.bot_colour,)

        # check if they can delete messages
        dat = await permission(owner)
        if not dat["messages"]:
            return discord.Embed(title="Purge", description="You do not have permissions to purge messages!", colour=variables.bot_colour)
        
        # Now purge
        try:
            if user:
                deleted = []
                passes = 0
                passlim = 1 # It can retry 5 times // i give up
                t_amount = amount
                while t_amount > 0 and passes < passlim:
                    passes += 1
                    t_amount = amount * passes
                    r_delete = await channel.purge(
                        limit=t_amount, 
                        check=lambda m: m.author.id == user.id and not m.pinned and m.id != message_id,
                        reason=f"Command Initiated Purge by ID {owner.id} | {hex(owner.id)}"
                    )
                    deleted.extend(r_delete)
            else:
                deleted = await channel.purge(
                    limit=amount,
                    check=lambda m: not m.pinned and m.id != message_id,
                    reason=f"Command Initiated Purge by ID {owner.id} | {hex(owner.id)}"
                )
        except discord.Forbidden:
            return discord.Embed(title="Purge", description="I could not purge the target messages.", colour=variables.bot_colour)
        except discord.HTTPException:
            return discord.Embed(title="Purge", description="An error occurred while trying to purge.", colour=variables.bot_colour)

        purges: list = await database("server", "READ", "purges", serverid=server_id)

        # Save ban to db
        purges.append({
            "user": user.id if user else None,
            "at": time.time(),
            "by": owner.id,
            "amount": len(deleted),
            "type": "purge"
        })

        await database("server", "WRITE", "purges", purges, serverid=server.id)

        return discord.Embed(title="Purge", description=f"Purged {len(deleted)} messages" + (f" from {user.mention}." if user else "."), colour=variables.bot_colour)

    finally:
        await command_counter(owner.id, cmd_id, "purge", False)