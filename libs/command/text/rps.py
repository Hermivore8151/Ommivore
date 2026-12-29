"""
rock paper scissors command
run rps_setup() to setup
"""
from functools import partial
import logging
import discord
import uuid
import random
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, command_counter, database

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# Rock Paper Scissors commands
async def rps_main(user: discord.User, server: discord.Guild, hide: bool = False):
    """
    Purpose: Runs Rock Paper Scissors
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        hide: If the response from rock paper scissors should be hidden
    Returns: Discord embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "rps")

        logging.info(f"{user.name} [{user.id}] Ran rockpaperscissors with the parameters: [hide: {hide}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "rps", server_id=server_id, value=0)
        if not allowed:
            response = discord.Embed(title="Rock Paper Scissors", description=response, color=helpers.bot_colour)
            return response, None
        
        view = discord.ui.View()

        rock = discord.ui.Button(label="Rock", style=discord.ButtonStyle.primary)
        paper = discord.ui.Button(label="Paper", style=discord.ButtonStyle.primary)
        scissors = discord.ui.Button(label="Scissors", style=discord.ButtonStyle.primary)

        # rps main is the callback for the buttons
        rock.callback = partial(rps_callback, choice=0, owner=user, view=view, hide=hide)
        paper.callback = partial(rps_callback, choice=1, owner=user, view=view, hide=hide)
        scissors.callback = partial(rps_callback, choice=2, owner=user, view=view, hide=hide)

        view.add_item(rock)
        view.add_item(paper)
        view.add_item(scissors)

        # Turn the above code into a for loop

        embed = discord.Embed(title="Rock Paper Scissors", description=f"Choose one of rock, paper or scissors!", color=helpers.bot_colour)
        embed.set_footer(text=f"Owner: {user.name} [{user.id}]")
        return embed, view
    
    finally:
        await command_counter(user.id, cmd_id, "rps", False)

# Callback for RPS
async def rps_callback(interaction: discord.Interaction, choice: int, owner: discord.User, view: discord.ui.View, hide: bool):
    """
    Purpose: Rock Paper Scissors logic callback
    Params:
        interaction: The interaction of the button
        choice: The choice that was used
        owner: Who owns the callback message
        view: the embed view (buttons)
        hide: If the response should be ephemeral or not
    Returns: Discord embed
    """
    if interaction.user.id != owner.id:
        embed = discord.Embed(title="Rock Paper Scissors", description="You are not the owner of this command!", color=helpers.bot_colour)
        embed.set_footer(text=f"Owner: {interaction.user.name} [{interaction.user.id}] | Choice: {emojis[choice]}")

        await interaction.response.send_message(embed=embed, ephemeral=True)

        logging.debug(f"{interaction.user.name} [{interaction.user.id}] interacted with the RPS callback with the parameters: [choice: {choice}][hide: {hide}], Allowed: False")
        return
  
    logging.info(f"{interaction.user.name} [{interaction.user.id}] interacted with the RPS callback with the parameters: [choice: {choice}][hide: {hide}], Allowed: True")
    
    await interaction.response.defer()

    computer_choice = random.randint(0, 2)
    user_choice = choice
    emojis = ["`rock`", "`paper`", "`scissors`"]

    # Determine winner
    if computer_choice == choice:
        event = "It was a tie!"

    elif (computer_choice - choice) % 3 == 1:
        event = "The bot won!"

        r = await database(helpers.bot.user.id, "read", "rps_win_count")
        r += 1
        await database(helpers.bot.user.id, "write", "rps_win_count", r)


    else:
        event = f"{interaction.user.mention} won, 1 win was awarded!"
        old_total = await database(owner.id, "read", "rps_win_count")
        await database(owner.id, "write", "rps_win_count", old_total + 1)
    
    for item in view.children:
        item.disabled = True

    embed = discord.Embed(title="Rock Paper Scissors", description=f"The bot chose {emojis[computer_choice]} and {interaction.user.mention} chose {emojis[user_choice]}, {event}", color=helpers.bot_colour)
    embed.set_footer(text=f"Owner: {interaction.user.name} [{interaction.user.id}] | Choice: {emojis[choice]}")

    if hide:
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        await interaction.message.edit(embed=embed, view=view)