"""
Cat command
"""
import discord
import logging
import urllib
import random
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, command_counter
from libs.util.utils import async_get_request

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def cat_main(user: discord.User, server: discord.Guild, provider: str, quote: str):
    """
    Purpose: Cat main command
    Params:
        user: The user object of who sent the message
        server: The server where the command was ran
        provider: Which provier to use
        quote: A quote to attach to the image
    Returns: a discord embed with cat
    """

    # fix a weird issue where sometimes quote was returned as " quotehere"
    # discordapi™

    cmd_id = int(uuid.uuid4().int)
    
    quote = quote.strip()
    provider = provider.strip()

    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "coinflip")
        logging.info(f"{user.name} [{user.id}] Ran cat with the parameters: [provider: {provider}][quote: {quote}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "cat", server_id=server_id, value=0)

        if not allowed:
            return discord.Embed(title="Cat", description=response, color=helpers.bot_colour)
        
        if provider.upper() == "HTTP":
            baseurl = "https://http.cat/"
            provider = "http.cat"
            errors = [100, 101, 102, 103, 200, 201, 202, 203, 204, 205, 206, 207, 208, 214, 226, 300, 301, 302, 303, 304, 305, 307, 308, 400, 401, 402, 403, 404, 405, 406, 407, 408, 409, 410, 411, 412, 413, 414, 415, 416, 417, 418, 419, 420, 421, 422, 423, 424, 425, 426, 428, 429, 431, 444, 450, 451, 495, 496, 497, 498, 499, 500, 501, 502, 503, 504, 506, 507, 508, 509, 510, 511, 521, 522, 523, 525, 530, 599]

            try:
                if (not quote) or (int(quote) not in errors):
                    quote = random.choice(errors)
            except:
                quote = random.choice(errors)

            url = f"{baseurl}{quote}"
        
        elif provider.upper() == "CATAAS" or quote:
            baseurl = "https://cataas.com/cat"
            provider = "CATAAS" # Fixes some weird logic stuff
            if quote:
                sanitized_quote = quote.replace("&", "and").replace("?", "question mark")
                encoded_quote = urllib.parse.quote(sanitized_quote)
                baseurl += f"/says/{encoded_quote}"

            baseurl += "?json=True"

            r = await async_get_request(baseurl)
            r = r.json()
            url = r["url"]          

        else:
            provider = "THECATAPI"
            r = await async_get_request("https://api.thecatapi.com/v1/images/search")
            r = r.json()
            url = r[0]["url"]

        embed = discord.Embed(title="Cat", description="Here is your cat!", color=helpers.bot_colour)
        embed.set_image(url=url)
        embed.set_footer(text=f"Owner: {user.name} [{user.id}] | Provider: {provider} | Quote: {quote}")

        logging.debug(f"Cat ran by {user.name} [{user.id}] returned the URL {url} with the provider {provider} and the quote {quote}")

        return embed
    finally:
        await command_counter(user.id, cmd_id, "cat", False)