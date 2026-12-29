"""
colour command
Setup not required
"""
import logging
import discord
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter
from libs.util.images import async_generate_colour_image
from libs.util.utils import parse_colour_input, rgb_to_hsv_normalised

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def colour_main(user: discord.User, server: discord.Guild, colour: str = None):
    """
    Purpose: Generates a colour
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        colour: The target embed colour
    Returns: Discord embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "colour")

        logging.info(f"{user.name} [{user.id}] Ran colour with the parameters: [colour: {colour}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "colour", server_id=server_id)
        
        if not allowed:
            embed = discord.Embed(title="Colour", description=response, color=discord.Colour.random())
            return embed, None
        
        rgb, success = parse_colour_input(colour)

        image = await async_generate_colour_image(rgb)

        image_file = discord.File(fp=image, filename="colour.png")
        hex_code = "#{:02X}{:02X}{:02X}".format(*rgb)
        colour_display=int(hex_code[1:], 16)
        rgb_list = list(rgb)

        if not success:
            h,s, v = rgb_to_hsv_normalised(rgb_list)

            desc1 = f"We couldnt match your colour, or none was provided. Here is a random colour to compensate!"
            desc2 = """`hex:` `#FFFFFF`
`RGB:` `rgb(r, g, b)`
`hsv:` `hsv(h, s, v)`"""

            desc3 = f"""`{hex_code}`
`{rgb}`
`({h}, {s}, {v})`"""
            embed = discord.Embed(title="Colour", description=desc1, color=colour_display)
            embed.add_field(name="Formatting:", value=desc2, inline=True)
            embed.add_field(name="Colour:", value=desc3, inline=True)
        else:
            h,s, v = rgb_to_hsv_normalised(rgb_list)

            desc1 = f"""`hex:` `{hex_code}`
`RGB:` `{rgb}`
`HSV:` `({h}, {s}, {v})`"""
            embed = discord.Embed(title="Colour", description="Here is your colour!", color=colour_display)
            embed.add_field(name="Colour:", value=desc1)

        embed.set_image(url="attachment://colour.png") # Still dont get why it lets me define it up here and pass like so, but eh

        return embed, image_file
    
    finally:
        await command_counter(user.id, cmd_id, "colour", False)


    