"""
help command
"""
import logging
import discord
import uuid
import sys
import art
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter
from libs.command.helpers import all_command_names
from libs.util.ai import async_model_exists
from libs.util.utils import split_list
import libs.util.variables as helpers

from libs.command.text.admin import admin_main
from libs.command.text.user import user_main

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def process(arg, user, server):
    embed, view, text = None, None, None
    overrides = ["askai", "textart", "admin", "user", "help"]  # Commands with required overrides

    try:  # try to automatically read it from the json
        if arg.lower().strip() in overrides:  # Exit if the command requires custom logic
            raise FileNotFoundError

        if arg:
            # adjust for my own naming schemes, and american spelling
            arg_corrected = arg.lower().strip().replace("color", "colour").replace("rockpaperscissors", "rps").replace("rotate", "spin").replace("ttt", "tictactoe").replace("tic_tac_toe", "tictactoe")
            text = helpers.command_text["help"]["commands"][arg_corrected]
            view = None
        else:
            raise FileNotFoundError  # Placeholder for command not found

    except:  # account for missing aliases
        arg = arg.strip()
        match arg.lower():
            case "askai":
                text = helpers.command_text["help"]["commands"]["askai"]

                embed = discord.Embed(title="Help", description=text, color=helpers.bot_colour)

                exists, models = await async_model_exists()
                desc = " ".join(models)
                text = f"`{desc}`"

                embed.add_field(name="Available Models:", value=text)

            case "textart":
                text = helpers.command_text["help"]["commands"]["textart"]

                embed = discord.Embed(title="Help", description=text, color=helpers.bot_colour)

                view = discord.ui.View()
                fonts_button = discord.ui.Button(label="View Fonts", style=discord.ButtonStyle.primary)
                fonts_button.callback = lambda interaction: help_textart_callback(interaction)
                view.add_item(fonts_button)

            case "admin":
                embed = await admin_main(user, "")
                view = None

            case "user":
                embed = await user_main(user, server)
                view = None

            case _:
                text1 = helpers.command_text["help"]["base"]

                view = discord.ui.View()

                command_names = all_command_names()
                command_names.remove("all")

                list_commands = discord.ui.Button(label="List Commands", style=discord.ButtonStyle.primary)
                list_commands.callback = lambda interaction: help_help_callback(interaction)

                view.add_item(list_commands)

                # Split into chunks of 25
                MAX_OPTIONS = 25
                chunks = [command_names[i:i+MAX_OPTIONS] for i in range(0, len(command_names), MAX_OPTIONS)]

                for idx, chunk in enumerate(chunks, start=1):
                    options = [
                        discord.SelectOption(label=name.title()[:25], value=name)
                        for name in chunk
                    ]
                    dropdown = discord.ui.Select(
                        placeholder=f"Choose a command (page {idx})" if len(chunks) > 1 else "Choose a command",
                        options=options,
                        custom_id=f"help_dropdown_{idx}"
                    )
                    dropdown.callback = lambda interaction, c=chunk: help_dropdown_callback(interaction)
                    view.add_item(dropdown)

                embed = discord.Embed(title="Help", description=text1, color=helpers.bot_colour)

    if embed is None:
        embed = discord.Embed(title="Help", description=text, color=helpers.bot_colour)

    if view is None:
        view = discord.ui.View()

    return embed, view


async def help_main(user: discord.User, server: discord.Guild, arg: str = None):
    """
    Purpose: Help command
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        arg: The specific command to look for support for
    Returns: Discord embed
    """

    cmd_id = int(uuid.uuid4().int)

    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "help")

        embed = None

        logging.info(f"{user.name} [{user.id}] Ran help with the parameters: [arg: {arg}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "help", server_id=server_id, value=0)

        if not allowed:
            text = discord.Embed(title="Help", description=response, color=helpers.bot_colour)
            return text
        
        embed, view = await process(arg, user, server)

        embed.set_footer(text=f"Argument: {arg} | Owner: {user.name} [{user.id}]")

        return embed, view
    finally:
        await command_counter(user.id, cmd_id, "help", False)

############################################################################################################################################################################################################################################
# region CALLBACKS
############################################################################################################################################################################################################################################

async def help_dropdown_callback(interaction: discord.Interaction):
    await interaction.response.defer()

    value = interaction.data["values"][0]

    embed, view = await process(value, interaction.user, interaction.guild)

    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

async def help_help_callback(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    text = helpers.command_text["help"]["list"]

    embed = discord.Embed(title="Help - Commands", description=text, colour=helpers.bot_colour)
    
    await interaction.followup.send(embed=embed, ephemeral=True)

async def help_textart_callback(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    font_ar = split_list(art.FONT_NAMES, 20)

    current_page = 0
    total_pages = len(font_ar)

    desc = "\n".join(font_ar[current_page])
    embed = discord.Embed(title="Available Fonts", description=f"```{desc}```", colour=helpers.bot_colour)
    embed.set_footer(text=f"Page {current_page+1}/{total_pages}")

    left = discord.ui.Button(label="<-", style=discord.ButtonStyle.primary, custom_id="prev")
    center = discord.ui.Button(label=f"{current_page+1}/{total_pages}", disabled=True, style=discord.ButtonStyle.secondary)
    right = discord.ui.Button(label="->", style=discord.ButtonStyle.primary, custom_id="next")

    left.callback = lambda i: help_textart_page_callback(i, font_ar, current_page - 1)
    right.callback = lambda i: help_textart_page_callback(i, font_ar, current_page + 1)

    view = discord.ui.View()
    view.add_item(left)
    view.add_item(center)
    view.add_item(right)

    await interaction.followup.send(embed=embed, view=view, ephemeral=True)

async def help_textart_page_callback(interaction: discord.Interaction, segments: list, page: int):
    total_pages = len(segments)
    page = max(0, min(page, total_pages - 1))

    desc = "\n".join(segments[page])
    embed = discord.Embed(title="Available Fonts", description=f"```{desc}```", colour=helpers.bot_colour)
    embed.set_footer(text=f"Page {page+1}/{total_pages}")

    left = discord.ui.Button(label="<-", style=discord.ButtonStyle.primary, custom_id="prev")
    center = discord.ui.Button(label=f"{page+1}/{total_pages}", disabled=True, style=discord.ButtonStyle.secondary)
    right = discord.ui.Button(label="->", style=discord.ButtonStyle.primary, custom_id="next")

    left.callback = lambda i: help_textart_page_callback(i, segments, page - 1)
    right.callback = lambda i: help_textart_page_callback(i, segments, page + 1)

    view = discord.ui.View()
    view.add_item(left)
    view.add_item(center)
    view.add_item(right)

    try:
        await interaction.response.edit_message(embed=embed, view=view)
    except:
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)