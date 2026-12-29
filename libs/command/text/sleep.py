"""
sleep command
run sleep_setup() to setup
"""
from datetime import timedelta
from functools import partial
import logging
import discord
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import command_counter, check_state
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# Sleep command
async def sleep_main(owner: discord.User, server: discord.Guild, hide: bool = True):
    """
    Purpose: Allows a user to "sleep" by muting them for the select amount of time
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        hide: If the command is ephemeral (Slash commands)
    Returns: Discord embed
    """

    cmd_id = int(uuid.uuid4().int)

    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(owner.id, server_id, "sleep")

        logging.info(f"{owner.name} [{owner.id}] Ran sleep, Allowed: {allowed}")

        await command_counter(owner.id, cmd_id, "sleep", server_id=server_id)

        if not allowed:
            return discord.Embed(title="Sleep", description=response, colour=helpers.bot_colour), None
        
        text = """Are you sure? Only server moderators can unmute you after this.
If you are sure, choose a time below"""
        embed = discord.Embed(title="Sleep", description=text, color=helpers.bot_colour)

        view = discord.ui.View()
        selections = discord.ui.Select(placeholder="Choose a time.", min_values=1, max_values=1,
        options=[
            discord.SelectOption(label="1 Hour", description="Sleep for 1 hour", value=1),
            discord.SelectOption(label="2 Hours", description="Sleep for 2 hours", value=2),
            discord.SelectOption(label="3 Hours", description="Sleep for 3 hours", value=3),
            discord.SelectOption(label="4 Hours", description="Sleep for 4 hours", value=4),
            discord.SelectOption(label="5 Hours", description="Sleep for 5 hours", value=5),
            discord.SelectOption(label="6 Hours", description="Sleep for 6 hours", value=6),
            discord.SelectOption(label="7 Hours", description="Sleep for 7 hours", value=7),
            discord.SelectOption(label="8 Hours", description="Sleep for 8 hours", value=8)
        ])

        selections.callback = partial(sleep_callback, owner=owner, view=view, hide=hide)

        view.add_item(selections)

        return embed, view
        
    finally:
        await command_counter(owner.id, cmd_id, "sleep", False)

async def sleep_callback(interaction: discord.Interaction, owner: discord.User, view: discord.ui.View, hide: bool):
    """
    Purpose: 
    Params:
        interaction: The interaction instance
        owner: The user object who sent the message
        view: The message view (buttons) of the original message
        hide: If the response should be hidden
    Returns: Discord embed
    """

    await interaction.response.defer()

    try:
        selected = interaction.data['values'][0]
        hours = int(selected)
    except Exception:
        embed = discord.Embed(title="Sleep", description="Something went wrong!", color=helpers.bot_colour)
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    if interaction.user != owner:
        embed = discord.Embed(title="Sleep", description=f"You are not {owner.mention}, you cannot use this!")
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    try:
        await interaction.user.timeout(timedelta(hours=hours), reason=f"Sleeping for {hours} hours")
        text = f"Sleeping for {hours} hours."
    except Exception as e:
        text = "Something went wrong. I may not have sufficient permissions to time you out."

    embed = discord.Embed(title="Sleep", description=text, color=helpers.bot_colour)
    embed.set_footer(text=f"Owner: {interaction.user.name} [{interaction.user.id}] | Choice: {hours} Hours")

    await interaction.followup.send(embed=embed, ephemeral=hide)

    # Disable the selection menu
    for child in view.children:
        child.disabled = True
    try:
        await interaction.message.edit(view=view)  # Edit original message to disable menu
    except Exception as e:
        logging.warning(f"Couldn't edit message to disable view: {e}")