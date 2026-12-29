"""
Subroutines used within commands or for the bot
"""
from discord.ext import commands
from PIL import Image
import subprocess
import importlib
import discord
import asyncio
import logging
import random
import sys
import os
import re

sys.path.append(os.getcwd())

from libs.util.utils import async_load_image, async_colour_average, async_image_to_bytesio
from libs.util.images import async_explode_img, async_tint_img
from libs.database.database import database
import libs.util.variables as variables

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

def helpers_setup():
    """
    Purpose: Setup for command.helpers
    Params: None
    Returns: Nothing
    """
    global bot
    global profile_colour_queue

    global guild_tasks
    global voice_state

    guild_tasks = {}
    voice_state = {}


    bot = variables.bot
    profile_colour_queue = []

############################################################################################################################################################################################################################################
# region FUNCTIONS
############################################################################################################################################################################################################################################

############################################################################################################################################################################################################################################
# region GENERAL
############################################################################################################################################################################################################################################

# Restart the bot
def restart_bot(delay=3):
    """
    Purpose: Restarts the discord bot
    Params:
        delay: How long to wait before restart
    Returns: Nothing
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(asyncio.sleep(delay))
    script_path = os.path.abspath("!Chatbot_V2.py")  # Ensure absolute path
    subprocess.Popen([sys.executable, script_path])  # Start new process
    loop.run_until_complete(bot.close()) # try and halt the previous bot
    loop.close()

def all_command_names():
    """
    Purpose: Returns all of the command names
    Params: None
    Returns: List of commands
    """
    commands = []
    for filename in os.listdir("./cogs"):
        name = filename[:-3]
        if not name.startswith("_"): # Skip non command cogs
            commands.append(name)
    commands.append("all")

    return commands

async def load_commands(bot: commands.Bot, cog: str = None):
    """
    Purpose: Reloads all modules in PROJECT_PATHS, then reloads/loads all cogs in ./cogs/.
    Params:
        bot: The discord bot object
    Returns: Nothing
    """

    # Project folders to reload modules from
    PROJECT_PATHS = [
        os.path.abspath("cogs"),
        os.path.abspath("libs"),
]

    async def reload_module_async(module):
        """
        Purpose: Runs importlib.reload in a thread to avoid blocking the event loop.
        Params:
            module: The module to reload
        Returns: A Co-Routine as importlib.reload
        """
        return await asyncio.to_thread(importlib.reload, module)

    # Collect modules
    seen_modules = set()
    modules_to_reload = []

    for name, module in sys.modules.items():
        if (
            module
            and hasattr(module, "__file__")
            and module.__file__ is not None
        ):
            mod_path = os.path.abspath(module.__file__)
            if any(mod_path.startswith(p) for p in PROJECT_PATHS):
                if module not in seen_modules:
                    seen_modules.add(module)
                    modules_to_reload.append(module)

    logging.debug(f"Found {len(modules_to_reload)} modules to reload.")

    # reload modules
    if modules_to_reload:
        await asyncio.gather(*(reload_module_async(m) for m in modules_to_reload))

    # reload cogs
    if cog is None:
        count = 0
        for filename in os.listdir("./cogs"):
            if filename.endswith(".py") and filename != "__init__.py":
                cog_name = f"cogs.{filename[:-3]}"
                try:
                    try:
                        await bot.reload_extension(cog_name)
                    except commands.ExtensionNotLoaded:
                        await bot.load_extension(cog_name)
                    count += 1
                    logging.info(f"Loaded cog: {cog_name}")
                except Exception as e:
                    logging.fatal(f"Failed to load cog {cog_name}: {e}")

        logging.info(f"Reloaded {count} cogs.")
    else:
        cog_name = cog_name = cog if cog.startswith("cogs.") else f"cogs.{cog}"
        try:
            await bot.reload_extension(cog_name)
            logging.info(f"Reloaded {cog}")
        except commands.ExtensionNotLoaded:
            await bot.load_extension(cog_name)
            logging.info(f"Loaded {cog}")
        except Exception as e:
            logging.fatal(f"Failed to load cog {cog}: {e}")


async def update_profile(
    rgb: tuple[int] | bool = True, 
    queue: bool = False,
    queue_position: int = -1,
    profile: Image.Image | str = f"http://{variables.local_webserver_ip}:{variables.local_webserver_port}/cdn/pfpdata1",
    banner: Image.Image | str = f"http://{variables.local_webserver_ip}:{variables.local_webserver_port}/cdn/pfpdata2"
    ):
    """
    Purpose: Updates the profile of the bot, random, or the oldest in queue if nothing is passed
    Params:
        rgb: RGB Tuple (R, G, B) of the tint OR Boolean (False to skip tinting, True to randomise the tint)
        queue: If it should add it to the queue, rather than update the file instantly
            > This returns a value of the position in queue and the current queue (queue, position)
            > If any value is over 255, it doesnt add to queue.
        queue_position: The position in queue it should try to insert the colour to, by default it adds to the end
        profile:  URL or Image.Image of the profile
        banner: URL or Image.Image of the banner
    Returns:
        None on typical call
        On Queue: The list of colours in queue, the position that the queued colour was put
        > If RGB is over 255, it doesnt queue anything.
    """

    if queue: # Has been queued, add the RGB
        add = True
        for c in rgb:
            try:
                if c > 255 or c < 0:
                    add = False
            except:
                add = False

        if add:
            profile_colour_queue.insert(
                len(profile_colour_queue) if queue_position == -1 else queue_position, 
                rgb
            )
            logging.debug("A colour was added to the bots profile queue")
        return profile_colour_queue, len(profile_colour_queue) if queue_position == -1 else queue_position

    # Load profiles from webserver
    images = await asyncio.gather(
        async_load_image(profile),
        async_load_image(banner)
    )

    profile = images[0]
    banner = images[1]

    # Tint them
    if isinstance(rgb, bool) and rgb: # If its a bool and is true, randomise it
        if not profile_colour_queue:
            rgb = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
        else:
            rgb = profile_colour_queue.pop(0)
    if rgb:
        images = await asyncio.gather(
            async_tint_img(profile, rgb),
            async_tint_img(banner, rgb)
        )

    profile = images[0]
    banner = images[1]

    # Resize so it doesnt take a decade
    profile = await asyncio.to_thread(profile.resize, (520, 520))

    # Okay i blow up
    profile_exploded = await async_explode_img(profile)

    banner_bytes = await async_image_to_bytesio(banner)
    
    # Update Discord profile and embed colour
    await bot.user.edit(
        avatar=profile_exploded.getvalue(),
        banner=banner_bytes.getvalue()
    )

    avg_colour = await async_colour_average(profile)
    int_rgb = (avg_colour[0] << 16) + (avg_colour[1] << 8) + avg_colour[2]
    variables.update_variable("bot_colour", int_rgb)

async def permission(member: discord.Member):
    perms = member.guild_permissions
    admin = await database(member.id, "READ", "admin")
    admin = admin > 2
    return {
        "moderator": (
            perms.administrator
            or perms.kick_members
            or perms.ban_members
            or perms.moderate_members
            or perms.manage_guild
            or perms.manage_messages
            or admin
        ),
        "administrator": perms.administrator or admin,
        "manage_guild": perms.manage_guild or admin,
        "ban": perms.ban_members or admin,
        "kick": perms.kick_members or admin,
        "timeout": perms.moderate_members or admin,
        "mute": perms.mute_members or perms.moderate_members or admin,  # depends if voice-mute or timeout
        "unban": perms.ban_members or admin,
        "unmute": perms.mute_members or perms.moderate_members or admin,
        "messages": perms.manage_messages or admin
    }

async def check_action_allowed(
    action: str,
    owner: discord.Member,
    target: discord.Member,
    server: discord.Guild,
    ) -> tuple[bool, discord.Embed | None]:
    """
    Purpose:
        Check whether a moderation action (ban, kick, mute, timeout, unban, unmute) can be applied.
    Params:
        action: The action to perform (One of: ban, kick, mute (or timeout), unban, unmute)
        owner: The person trying to 
    Returns:
        (allowed: bool, embed: discord.Embed | None)
        - allowed = True if the action can continue
        - embed = error embed if not allowed
    """

    a_data = await asyncio.gather(
        database(owner.id, "READ", "admin"),
        database(target.id, "READ", "admin")
    )
    admin_level = a_data[0]
    target_admin_level = a_data[1]

    me = server.me
    perms = me.guild_permissions

    # Required permissions per action
    required_perms = {
        "ban": perms.ban_members,
        "kick": perms.kick_members,
        "timeout": perms.moderate_members,
        "mute": perms.mute_members or perms.moderate_members,  # depends if voice-mute or timeout
        "unban": perms.ban_members,
        "unmute": perms.mute_members or perms.moderate_members,
    }

    # does the bot have perms
    if not required_perms.get(action, False):
        return False, f"I do not have permission to {action} members."

    # does the user have perms
    dat = await permission(owner)
    if not dat.get(action, False) and admin_level < 3 and owner != server.owner:
        return False, f"You do not have permission to {action} members."

    # Check if the bot is a higher level than the target user
    if not isinstance(target, discord.Member):
        return True, None
    
    if target.top_role >= me.top_role:
        return False, f"I cannot {action} {target.mention} because their role is higher than or equal to mine."

    if admin_level < 3 and owner != server.owner:
        # Block if EITHER the Discord role hierarchy is insufficient OR the internal admin level is insufficient.
        if target.top_role >= owner.top_role:
            return False, f"You cannot {action} {target.mention} due to Discord role hierarchy."
        
        if target_admin_level > admin_level:
            return False, f"You cannot {action} {target.mention} due to Internal hierarchy."
        
    return True, None

async def paginate_callback(
    interaction: discord.Interaction,
    owner: discord.User,
    segments: list[list[str]],
    title: str,
    header_text: str = "",
    joiner: str = "\n",
    codeblock = True
):
    if interaction.user.id != owner.id:
        await interaction.response.defer()
        embed = discord.Embed(title=title, description="You are not the owner, you can't change the page.", colour=variables.bot_colour)
        await interaction.followup.send(embed=embed, ephemeral=True)
        return

    # Parse page state from the disabled center button
    for item in interaction.message.components[0].children:
        if item.disabled and "/" in item.label:
            current_page, total_pages = map(int, item.label.split("/"))
            current_page -= 1
            break
    else:
        await interaction.followup.send(discord.Embed(title=title, description="Unknown Button.", colour=variables.bot_colour), ephemeral=True)
        return

    # Detect which button
    button_id = interaction.data.get("custom_id")
    if button_id == "next":
        current_page += 1
    elif button_id == "prev":
        current_page -= 1
    else:
        await interaction.followup.send(discord.Embed(title=title, description="Unknown Button.", colour=variables.bot_colour), ephemeral=True)
        return

    current_page = max(0, min(current_page, total_pages - 1))

    # Rebuild buttons
    left = discord.ui.Button(label="<-", style=discord.ButtonStyle.primary, custom_id="prev")
    center = discord.ui.Button(label=f"{current_page+1}/{total_pages}", disabled=True, style=discord.ButtonStyle.secondary)
    right = discord.ui.Button(label="->", style=discord.ButtonStyle.primary, custom_id="next")

    left.callback = lambda i: paginate_callback(i, owner, segments, title, header_text, joiner, codeblock)
    right.callback = lambda i: paginate_callback(i, owner, segments, title, header_text, joiner, codeblock)

    view = discord.ui.View()
    view.add_item(left)
    view.add_item(center)
    view.add_item(right)

    if codeblock:
        desc = header_text + f"```\n{joiner.join(segments[current_page])}```"
    else:
        desc = header_text + joiner.join(segments[current_page])
        
    embed = discord.Embed(title=title, description=desc, colour=variables.bot_colour)

    try:
        await interaction.response.edit_message(embed=embed, view=view)
    except:
        await interaction.followup.send(embed=embed, view=view, ephemeral=True)

def make_paginator(
    owner: discord.User,
    segments: list[list[str]],
    title: str,
    header_text: str = "",
    joiner: str = "\n",
    codeblock = True
    ) -> tuple[discord.Embed, discord.ui.View | None]:
    if not segments:
        # fallback when no data to paginate
        embed = discord.Embed(
            title=title,
            description=header_text + "No results found.",
            colour=variables.bot_colour
        )
        return embed, None

    total_pages = len(segments)
    page = 0

    # Build buttons
    left = discord.ui.Button(label="<-", style=discord.ButtonStyle.primary, custom_id="prev")
    center = discord.ui.Button(label=f"{page+1}/{total_pages}", disabled=True, style=discord.ButtonStyle.secondary)
    right = discord.ui.Button(label="->", style=discord.ButtonStyle.primary, custom_id="next")

    left.callback = lambda i: paginate_callback(i, owner, segments, title, header_text, joiner, codeblock)
    right.callback = lambda i: paginate_callback(i, owner, segments, title, header_text, joiner, codeblock)

    view = discord.ui.View()
    view.add_item(left)
    view.add_item(center)
    view.add_item(right)
    
    if codeblock:
        desc = header_text + f"```\n{joiner.join(segments[page])}```"
    else:
        desc = header_text + joiner.join(segments[page])

    embed = discord.Embed(title=title, description=desc, colour=variables.bot_colour)

    return embed, view

async def get_user(user_input):
    """
    Accepts an int ID or a string (mention or ID),
    returns discord.User or None
    """
    if user_input is None:
        return None  # gracefully handle missing users

    # if it's already an int, use it directly
    if isinstance(user_input, int):
        user_id = user_input
    else:
        # parse mention or string ID
        match = re.match(r"<@!?(\d+)>", str(user_input))
        if match:
            user_id = int(match.group(1))
        else:
            try:
                user_id = int(user_input)
            except ValueError:
                return None  # invalid format

    # try cached lookup first
    user = bot.get_user(user_id)
    if user:
        return user

    # fetch from API as fallback
    try:
        return await bot.fetch_user(user_id)
    except:
        return None
    
class FakeUser:
    def __init__(self, user_id: int | None = None):
        self.id = user_id
        self.mention = f"<@{user_id}>" if user_id else "No User"

    def __repr__(self):
        return f"FakeUser(id={self.id})"
    
############################################################################################################################################################################################################################################
# region VOICE
############################################################################################################################################################################################################################################

async def join_channel(
    source,  # ctx or interaction
    timeout: int = 120,
    leave_if_empty: bool = True,
    move_to_user: bool = True
    ) -> discord.VoiceClient | None:
    """
    Purpose: Ensures the bot is in the author's VC.
    Background tasks:
        leave after timeout seconds of inactivity
        optionally leave if channel becomes empty
    Params:
        source: The message source
        timeout: seconds before idle disconnect (0 = disabled)
        leave_if_empty: auto-leave when channel empty
        move_to_user: move to user's channel if already connected
    Returns:
        a discord voice client if the user is connected, otherwise None
    """

    # normalise objects
    if isinstance(source, discord.Interaction):
        user = source.user
        guild = source.guild
    else:  # commands.Context
        user = source.author
        guild = source.guild

    if not user.voice:
        return None

    guild_id = guild.id
    channel = user.voice.channel
    voice_client = guild.voice_client

    try:
        # not connected → connect fresh
        if voice_client is None or not voice_client.is_connected():
            voice_client = await channel.connect()
        # already connected elsewhere → move
        elif move_to_user and voice_client.channel != channel:
            await voice_client.move_to(channel)

    except discord.errors.ConnectionClosed as e:
        if e.code == 4006:  # invalid session
            if voice_client:
                await voice_client.disconnect(force=True)
            voice_client = await channel.connect()
        else:
            raise

    # cancel old tasks
    if guild_id in guild_tasks:
        for task in guild_tasks[guild_id]:
            if not task.done():
                task.cancel()

    tasks = []

    if timeout > 0:
        async def disconnect_later():
            try:
                await asyncio.sleep(timeout)
                if voice_client and voice_client.is_connected() and not voice_client.is_playing():
                    await voice_client.disconnect()
            except asyncio.CancelledError:
                pass

        tasks.append(asyncio.create_task(disconnect_later()))

    if leave_if_empty:
        async def watcher():
            try:
                while True:
                    await asyncio.sleep(10)
                    if not voice_client or not voice_client.is_connected():
                        break
                    if len(voice_client.channel.members) == 1:
                        await voice_client.disconnect()
                        break
            except asyncio.CancelledError:
                pass

        tasks.append(asyncio.create_task(watcher()))

    guild_tasks[guild_id] = tasks
    return voice_client

async def channel_state(
    gid: int | str,
    data: dict = None
    ) -> dict:
    """
    Purpose: Reads and sets the voice channel state of the bot (per guild)
    Params:
        gid: The guild ID
        data: The data to set the state to
    Returns:
        a dictionary of the current voice state
    """
    gid = int(gid)

    if gid not in voice_state:
        voice_state[gid] = {
            "tts": False, 
            "music": False
        }

    if data is not None:
        required_keys = {"tts", "music"}
        if not required_keys.issubset(data.keys()):
            raise KeyError(f"Missing required keys: {required_keys}")
        voice_state[gid] = data

    return voice_state[gid]

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

if __name__ != "__main__":
    helpers_setup()