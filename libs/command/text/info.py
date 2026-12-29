"""
info command
run info_setup() to setup
"""
import asyncio
import logging
import discord
import uuid
import time
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter, database
from libs.util.utils import unix_to_time_elapsed, async_get_request
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# info command, returns a bunch of info
async def info_main(owner: discord.User, server: discord.Guild, user: discord.User, start_time: float):
    """
    Purpose: Returns general information about the system, the user and the bot
    Params:
        owner: The user who sent the message
        server: The discord server the message was sent in
        user: The user object to target
        start_time: The time the bot was started (Unix timestamp)
    Returns: Discord embed
    """

    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(owner.id, server_id, "info")

        logging.info(f"{owner.name} [{owner.id}] Ran info with the parameters: [user: {user.name} [{user.id}]], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "info", server_id=server_id)

        if not allowed:
            response = discord.Embed(title="Info", description=response, color=helpers.bot_colour)
            return response

        bot_uptime = unix_to_time_elapsed(time.time() - start_time)

        bot_latency = f"{round(helpers.bot.latency * 1000, 2)} ms"

        # Get user information
        if user.avatar:
            discord_avatar_link = user.avatar.url
        else: 
            discord_avatar_link = user.default_avatar.url

        discord_name = user.name
        
        try:
            g_user = await server.fetch_member(user.id)
            discord_nickname = g_user.display_name
        except Exception as e:
            discord_nickname = user.display_name
        discord_id = user.id

        roblox_request_data = await asyncio.gather(
            # Roblox ID
            async_get_request(f"https://api.blox.link/v4/public/guilds/1299397064165429360/discord-to-roblox/{user.id}",  headers={"Authorization" : helpers.bloxlink_token}),
            async_get_request(f"https://registry.rover.link/api/guilds/1299397064165429360/discord-to-roblox/{user.id}", headers={"Authorization": f"Bearer {helpers.rover_token}"})
        )

        try:
            try: # Bloxlink API
                r = roblox_request_data[0]
                r = r.json()
                roblox_id = r["robloxID"]
            except: # RoVer API
                r = roblox_request_data[1]
                r = r.json()
                roblox_id = r["robloxId"]
        except:
            roblox_id = None

        request_data = await asyncio.gather(
            # Roblox data
            async_get_request(f"https://users.roblox.com/v1/users/{roblox_id}"),
            async_get_request(f"https://friends.roblox.com/v1/users/{roblox_id}/friends/count"),
            async_get_request(f"https://friends.roblox.com/v1/users/{roblox_id}/followers/count"),
            async_get_request(f"https://thumbnails.roblox.com/v1/users/avatar?userIds={roblox_id}&size=420x420&format=png&isCircular=false"),

            # System data
            # async_get_request(f"http://{helpers.local_webserver_ip}:{helpers.local_webserver_port}/api/server/status"),
            # async_get_request(f"http://{helpers.local_webserver_ip}:{helpers.local_webserver_port}/api/environment/temperature")
        )

        # Get roblox information
        if roblox_id:
            roblox_data = request_data[0:4]

            roblox_info = roblox_data[0]
            roblox_info = roblox_info.json()
            roblox_user = roblox_info["name"]
            roblox_display = roblox_info["displayName"]

            roblox_friend_count = roblox_data[1]
            roblox_friend_count = roblox_friend_count.json()
            roblox_friend_count = roblox_friend_count["count"]

            roblox_follow_count = roblox_data[2]
            roblox_follow_count = roblox_follow_count.json()
            roblox_follow_count = roblox_follow_count["count"]

            roblox_avatar = roblox_data[3]
            roblox_avatar = roblox_avatar.json()
            roblox_avatar_link = roblox_avatar["data"][0]["imageUrl"]

            roblox_dat = f"""Username: [`{roblox_user}`](https://www.roblox.com/users/{roblox_id}/profile)
Display Name: `{roblox_display}`
ID: `{roblox_id}`
Avatar: [Link]({roblox_avatar_link})
Friends: `{roblox_friend_count}`
Followers: `{roblox_follow_count}`"""
            
        else:
            roblox_id = None

        # system_data = request_data[4:6]

        # sys_data = system_data[0]
        # env_data = system_data[1]

        # sys_data = sys_data.json()
        # env_data = env_data.json()
        

        # Test the database for information
        db_latency_start = time.time()
        userinfo = await database(user.id, "read", "all")
        db_latency_end = time.time()

        database_latency = f"{round((db_latency_end - db_latency_start) * 1000, 2)} ms"

        ttt_wins = userinfo["ttt_win_count"]
        rps_wins = userinfo["rps_win_count"]

        wins_total = ttt_wins + rps_wins

        discord_dat=f"""Username: `{discord_name}`
Display Name: `{discord_nickname}`
ID: `{discord_id}`
Avatar: [Link]({discord_avatar_link})"""

        user_win_dat = f"""Rock Paper Scissors: `{rps_wins}`
Tic Tac Toe: `{ttt_wins}`
Total: `{wins_total}`"""

        bot_dat = f"""Users: `{len(helpers.bot.users)}`
Servers: `{len(helpers.bot.guilds)}`
Uptime: `{bot_uptime}`
Latency: `{bot_latency}`
DB Latency: `{database_latency}`"""

        # sys_dat = f"""Uptime: `{sys_data["sys_uptime"]}`
# CPU: `{round(sys_data["cpu"]["utilisation"], 2)}% [{round(sys_data["cpu"]["frequency"], 2)} GHz][{round(sys_data["cpu"]["temperature"], 2)} °C][{round(sys_data["cpu"]["wattage"], 2)} W]`
# GPU: `{round(sys_data["gpu"]["utilisation"], 2)}% [{round(sys_data["gpu"]["frequency"], 2)} GHz][{round(sys_data["gpu"]["temperature"], 2)} °C][{round(sys_data["gpu"]["wattage"], 2)} W]`
# RAM [Physical]: `{round(sys_data["memory"]["physical"]["used"], 2)}/{round(sys_data["memory"]["physical"]["committed"], 2)} GB [{round(sys_data["memory"]["physical"]["utilisation"], 2)}%]`
# RAM [Virtual]: `{round(sys_data["memory"]["virtual"]["used"], 2)}/{round(sys_data["memory"]["virtual"]["committed"], 2)} GB [{round(sys_data["memory"]["virtual"]["utilisation"], 2)}%]`
# Network: `{round(sys_data["network"]["down"])} ↓ {round(sys_data["network"]["up"])} ↑ Kbit/s`
# Environment: `{env_data["temperature"]} °C, {env_data["humidity"]} % Humidity`"""
        
        embed = discord.Embed(title = "Info", color=helpers.bot_colour)
        embed.set_footer(text=f"User: {user.name} [{user.id}] | Owner: {owner.name} [{owner.id}]")

        # Set images
        embed.set_thumbnail(url=discord_avatar_link)
        if roblox_id is None:
            embed.add_field(name="Discord:", value=discord_dat, inline=True)
            embed.add_field(name="User Wins:", value=user_win_dat, inline=True)
            embed.add_field(name="\u200b", value="\u200b", inline=False) # Make it 2 per row by having an invisible field
            embed.add_field(name="Bot:", value=bot_dat, inline=True)
            # embed.add_field(name="System:", value=sys_dat, inline=True)
            # embed.add_field(name="\u200b", value="\u200b", inline=False) # Pt2 of comment above
            
        else:
            embed.add_field(name="Discord:", value=discord_dat, inline=True)
            embed.add_field(name="User Wins:", value=user_win_dat, inline=True)
            embed.add_field(name="\u200b", value="\u200b", inline=False) # Make it 2 per row by having an invisible field
            embed.add_field(name="Roblox:", value=roblox_dat, inline=True)
            embed.add_field(name="Bot:", value=bot_dat, inline=True)
            # embed.add_field(name="\u200b", value="\u200b", inline=False) # Pt2 of comment above
            # embed.add_field(name="System:", value=sys_dat, inline=True)

        # region Use a for loop
        # try and add them, if the element is none, dont add it
        # every 3, add an empty embed to ensure its formatted properly
                 
        return embed
    
    finally:
        await command_counter(user.id, cmd_id, "info", False)