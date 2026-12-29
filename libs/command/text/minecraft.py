"""
minecraft command
run minecraft_setup() to setup
"""
import logging
import discord
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, database, command_counter
from libs.util.utils import async_get_request, async_mc_command

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def minecraft_main(owner: discord.User, server: discord.Guild, command: str):
    """
    Purpose: Returns information about the minecraft server, or runs a command via rcon
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        command: Minecraft command to run (Displays default message if none provided, or if lacking permissions)
    Returns: Discord embed
    """

    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(owner.id, server_id, "minecraft")

        logging.info(f"{owner.name} [{owner.id}] Ran minecraft, Allowed: {allowed}")

        await command_counter(owner.id, cmd_id, "minecraft", server_id=server_id, value=0)

        if not allowed:
            response = discord.Embed(title="Minecraft", description=response, color=helpers.bot_colour)
            return response
        
        is_admin = await database(owner.id, "READ", "admin")
        
        if command and is_admin > 2:
            r = await async_mc_command(command)
            response = discord.Embed(title="Minecraft", description=f"Response: ```\n{r}```", color=helpers.bot_colour)
            response.set_footer(text=f"Owner: {owner.name} [{owner.id}] | Command: {command}")
            return response

        dat = await async_get_request(f"http://{helpers.local_webserver_ip}:{helpers.local_webserver_port}/api/minecraft/status")
        dat = dat.json()

        modded = dat["modded"]
        vanilla = dat["vanilla"]

        m_player_count = modded["players"]["count"]
        m_player_list = modded["players"]["list"]
        m_tps = modded["tps"]["string"]

        v_player_count = vanilla["players"]["count"]
        v_player_list = vanilla["players"]["list"]
        v_tps = vanilla["tps"]["string"]

        if m_player_list.strip() == "":
            m_player_list = "No one :("
        
        if v_player_list.strip() == "":
            v_player_list = "No one :("
        
        text1 = helpers.command_text["minecraft"]["text1"]
        text2 = helpers.command_text["minecraft"]["text2"]
        text3 = helpers.command_text["minecraft"]["text3"]
        text4 = helpers.command_text["minecraft"]["text4"]
        text5 = helpers.command_text["minecraft"]["text5"]

        text1 = text1.replace("MINECRAFTIP", str(helpers.minecraft_ip)).replace("MODVERSION", helpers.java_mod_version)
        text2 = text2.replace("PLAYERCOUNT", str(m_player_count)).replace("PLAYERLIST", m_player_list).replace("TPS_VAL", str(m_tps))
        text3 = text3.replace("VANILLABEDROCK", str(helpers.vanilla_data["ips"]["bedrock"])).replace("VANILLAJAVA", str(helpers.vanilla_data["ips"]["java"]))
        text4 = text4.replace("PLAYERCOUNT", str(v_player_count)).replace("PLAYERLIST", v_player_list).replace("TPS_VAL", str(v_tps))

        response = discord.Embed(title="Minecraft", description=text1, color=helpers.bot_colour)
        response.add_field(name="Java Stats:", value=text2, inline=False)
        response.add_field(name="-----------------------------------------------------", value=text3, inline=False)
        response.add_field(name="Bedrock Stats:", value=text4, inline=False)
        response.add_field(name="Support", value=text5, inline=False)
        response.set_footer(text=f"Owner: {owner.name} [{owner.id}]")

        return response
    finally:
        await command_counter(owner.id, cmd_id, "minecraft", False)