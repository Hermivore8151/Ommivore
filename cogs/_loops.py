from discord import Activity, ActivityType
from discord.ext import commands, tasks
import colorsys
import datetime
import discord
import asyncio
import logging
import random
import time

import os
import sys

sys.path.append(os.getcwd())


from libs.util.utils import unix_to_time_elapsed, async_get_request
from libs.database.database import clean_file, database
from libs.command.helpers import update_profile
import libs.util.variables as helpers

class Loops(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.status_lock = asyncio.Lock()
        self.c_status = 0

        self.ban_handler.start()
        self.update_status.start()
        self.update_profile.start()
        self.clean_database.start()

    def cog_unload(self):
        self.ban_handler.cancel()
        self.update_status.cancel()
        self.update_profile.cancel()
        self.clean_database.cancel()

    @tasks.loop(minutes=1)
    async def ban_handler(self):
        async def check_ban(id):
            bans = await database("server", "READ", "bans", serverid=id)
            for ban in bans:
                if ban["type"] != "ban" or not ban["active"] or ban["until"] == -1:
                    continue  # skip irrelevant/perm bans

                # Ban has expired
                if ban["until"] <= time.time():
                    userid = ban["user"]
                    try:
                        server = await self.bot.fetch_guild(id)
                        await server.unban(discord.Object(id=userid))
                    except discord.NotFound:
                        return [id, userid]  # still mark inactive in DB
                    except discord.Forbidden:
                        return False
                    except discord.HTTPException as e:
                        return False
                
                    return [id, userid]

            return False

        async def update_record(userid, serverid):
            bans = await database("server", "READ", "bans", serverid=serverid)
            # Wipe existing records
            for ban in bans:
                if ban["user"] == userid and ban["type"] == "ban":
                    pos = bans.index(ban)
                    ban["active"] = False
                    bans[pos] = ban

            await database("server", "WRITE", "bans", bans, serverid=serverid)

        serverids = await asyncio.to_thread(os.listdir, "./serverdata")

        results = await asyncio.gather(*(check_ban(id) for id in serverids))

        results = [r for r in results if r] # Remove falses

        await asyncio.gather(*(update_record(userid, serverid) for serverid, userid in results))

    @tasks.loop(seconds=5)
    async def update_status(self):
        return # temporary
        if self.status_lock.locked():
            logging.warning("Status lock was triggered - skipping this cycle")
            return

        async with self.status_lock:
            try:
                uptime = unix_to_time_elapsed(time.time() - helpers.start_time)
                dat = await asyncio.gather(
                    async_get_request(f"http://{helpers.local_webserver_ip}:{helpers.local_webserver_port}/api/server/status"),
                    async_get_request(f"http://{helpers.local_webserver_ip}:{helpers.local_webserver_port}/api/environment/temperature")
                )

                sys_data = dat[0].json()
                env_data = dat[1].json()

                current_time = datetime.datetime.now().strftime("%I:%M:%S %p")
                status_list = [
                    f'[{current_time}] Serving {len(self.bot.users)} Users',
                    f'[{current_time}] Serving {len(self.bot.guilds)} Servers',
                    f'[{current_time}] Online for {uptime}',
                    f'[{current_time}] CPU: {round(sys_data["cpu"]["utilisation"], 2)}% [{round(sys_data["cpu"]["frequency"], 2)} GHz] [{round(sys_data["cpu"]["temperature"], 2)} °C] [{round(sys_data["cpu"]["wattage"], 2)} W]',
                    f'[{current_time}] GPU: {round(sys_data["gpu"]["utilisation"], 2)}% [{round(sys_data["gpu"]["frequency"], 2)} GHz] [{round(sys_data["gpu"]["temperature"], 2)} °C] [{round(sys_data["gpu"]["wattage"], 2)} W]',
                    f'[{current_time}] Memory [Physical]: {round(sys_data["memory"]["physical"]["used"], 2)} / {round(sys_data["memory"]["physical"]["committed"], 2)} GB [{round(sys_data["memory"]["physical"]["utilisation"], 2)} %]',
                    f'[{current_time}] Memory [Virtual]: {round(sys_data["memory"]["virtual"]["used"], 2)} / {round(sys_data["memory"]["virtual"]["committed"], 2)} GB [{round(sys_data["memory"]["virtual"]["utilisation"], 2)} %]',
                    f'[{current_time}] Network IO: [{round(sys_data["network"]["down"])} ↓] [{round(sys_data["network"]["up"])} ↑] Kbit/s',
                    f'[{current_time}] Environment: {env_data["temperature"]} °C, {env_data["humidity"]} % Humidity',
                    f'[{current_time}] System Uptime: {sys_data["sys_uptime"]}'
                ]

                custom_status = Activity(type=ActivityType.custom, name="Custom status", state=status_list[self.c_status])
                logging.debug(f"Status set to: {self.c_status}")
                self.c_status = (self.c_status + 1) % len(status_list)

                await self.bot.change_presence(
                    activity=custom_status,
                    status=discord.Status.online
                )

            except asyncio.TimeoutError:
                logging.warning("Timed out while getting sys info from the webserver.")
            except Exception as e:
                logging.warning(f"Update Status failed: {e}")

    @tasks.loop(minutes=15)
    async def update_profile(self):
        try:
            await update_profile()
        except Exception as e:
            logging.warning(f"Profile Update failed: {e}")      

    @tasks.loop(minutes=1)
    async def clean_database(self):
        # to prevent the amount of wear this bot has created 
        return
        start_clean = time.time()

        # User files
        user_files = await asyncio.to_thread(os.listdir, "./userdata/")

        # Server files
        server_folders = await asyncio.to_thread(os.listdir, "./serverdata/")
        server_files = []
        for serverid in server_folders:
            path = f"./serverdata/{serverid}"
            files_in_server = await asyncio.to_thread(os.listdir, path)
            # Only clean JSON files
            files_in_server = [f for f in files_in_server if f.endswith(".json")]
            for file in files_in_server:
                server_files.append((file, serverid))  # keep serverid for clean_file

        # Clean user files
        user_tasks = [clean_file(f) for f in user_files if f.endswith(".json")]

        # Clean server files
        server_tasks = [clean_file(f, serverid=sid) for f, sid in server_files]

        await asyncio.gather(*(user_tasks + server_tasks))

        time_taken = round(time.time() - start_clean, 2)
        logging.debug(f"Cleaned {len(user_files) + len(server_files)} files in {time_taken} seconds.")  

    @ban_handler.before_loop
    async def before_ban_handler(self):
        await self.bot.wait_until_ready()
    
    @update_status.before_loop
    async def before_update_status(self):
        await self.bot.wait_until_ready()

    @update_profile.before_loop
    async def before_update_profile(self):
        await self.bot.wait_until_ready()

    @clean_database.before_loop
    async def before_clean_database(self):
        await self.bot.wait_until_ready()

async def setup(bot: commands.Bot):
    await bot.add_cog(Loops(bot))
