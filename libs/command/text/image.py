"""
image command
"""
import logging
import discord
import urllib
import uuid
import time
import sys
import os
import io

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import command_counter, check_state
from libs.util.utils import async_get_request

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def image_main(
    user: discord.User, 
    server: discord.Guild, 
    prompt: str, 
    model: str = "flux", 
    width: int = 1920, 
    height: int = 1080, 
    enhance: bool = True, 
    transparent: bool = False, 
    seed: int = None
    ):
    """
    Purpose: Generates an image via pollinations
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in

    Returns: Discord embed
    """
    try:
        server_id = server.id
    except:
        server_id = None

    cmd_id = int(uuid.uuid4().int)
    try:
        allowed, response = await check_state(user.id, server_id, "image")

        logging.info(f"{user.name} [{user.id}] Ran image with the parameters: [prompt: {prompt}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "image", server_id=server_id)
        
        if not allowed:
            embed = discord.Embed(title="Image", description=response, color=helpers.bot_colour)
            return embed, None

        start_timer = time.time()

        if not seed:
            seed = round(time.time())

        # Sanitize and URL-encode the prompt
        sanitized_prompt = prompt.replace("&", "and").replace("?", "question mark")
        encoded_prompt = urllib.parse.quote(sanitized_prompt)

        url = f"https://pollinations.ai/prompt/{encoded_prompt}"
        params = {
            "width": width,
            "height": height,
            "seed": seed,
            "model": model,
            "transparent": str(transparent).lower(),
            "enhance": str(enhance).lower(),
            "nologo": "true",
            "safe": "true",
            "referrer": helpers.pollinations_referral,
            "token": helpers.pollinations_token
        }

        response = await async_get_request(url, params=params)

        # Handle failed requests
        if isinstance(response, int) or not hasattr(response, "content"):
            embed = discord.Embed(
                title="Image",
                description=f"There was an error during generation. Code: `{response}`",
                color=helpers.bot_colour
            )
            return embed, None

        try:
            image_file = io.BytesIO(response.content)
            image_file.seek(0)
        except Exception as e:
            logging.error(f"Failed to read image content: {e}")
            embed = discord.Embed(
                title="Image",
                description="There was an error reading the image content.",
                color=helpers.bot_colour
            )
            return embed, None

        time_taken = time.time() - start_timer

        discord_file = discord.File(image_file, filename="generated_image.png")

        embed = discord.Embed(
            title="Image",
            description=f"{user.mention}, Here is your image!",
            color=helpers.bot_colour
        )
        embed.set_footer(
            text=f"Prompt: {prompt} | Time Taken: {round(time_taken, 2)} seconds. | Owner: {user.name} [{user.id}]"
        )
        embed.set_image(url="attachment://generated_image.png")

        return embed, discord_file
    finally:
        await command_counter(user.id, cmd_id, "image", False)