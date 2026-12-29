"""
info command
run info_setup() to setup
"""
import requests
import logging
import discord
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

async def ip_lookup_main(user: discord.User, server: discord.Guild, ip: str):
    """
    Purpose: Looks up the provided IP and returns information about it
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        ip: The IP to lookup, leave blank for random IP
    Returns: Discord embed
    """

    cmd_id = int(uuid.uuid4().int)

    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "iplookup")

        logging.info(f"{user.name} [{user.id}] Ran iplookup with the parameters: [ip: {ip}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "ipinfo", server_id=server_id)

        if not allowed:
            response = discord.Embed(title="IP Lookup", description=response, color=helpers.bot_colour)
            return response

        r = await async_get_request(f"https://ipinfo.io/{ip}/json")
        r = r.json()

        if r == server_ip:
            r = await async_get_request(f"https://ipinfo.io/{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(0,255)}/json")
            r = r.json()

        ip = r.get("ip")

        response = f"""Host: `{r.get("hostname", "N/A")}`
City: `{r.get("city", "N/A")}`
Region: `{r.get("region", "N/A")}`
Country: `{r.get("country", "N/A")}`
Coordinates: `{r.get("loc", "N/A")}`
Organisation: `{r.get("org", "N/A")}`
Postal: `{r.get("postal", "N/A")}`
Timezone: `{r.get("timezone", "N/A")}`
Anycast: `{r.get("anycast", "N/A")}`"""

        response = discord.Embed(title=f"IP Lookup [{ip}]", description=response, color=helpers.bot_colour)

        logging.debug(f"IP Lookup ran by {user.name} [{user.id}] with the IP {ip} returned: {response}")
                      
        return response
    finally:
        await command_counter(user.id, cmd_id, "iplookup", False)

if __name__ != "__main__":
    server_ip = requests.get("https://ipinfo.io/json")
    server_ip = server_ip.json()