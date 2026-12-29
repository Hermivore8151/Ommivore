"""
user command
run user_setup() to setup
"""
import logging
import discord
import time
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter, database
from libs.util.utils import unix_to_time_elapsed
from libs.command.helpers import update_profile
from libs.util.ai import async_model_exists
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################
async def user_main(owner: discord.User, server: discord.Guild, command: str = "", value1: str = "", value2: str = "", value3: str = ""):
    """
    Purpose: Used for configuring user settings
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        command: Command to be executed
        value1: argument 1 for command
        value2: argument 2 for command
        value3: argument 3 for command
    Returns: Discord embed
    """
    try:
        server_id = server.id
    except:
        server_id = None

    cmd_tag = "user"
    cmd_id = int(uuid.uuid4().int)
    
    try:
        allowed, response = await check_state(owner.id, server_id, "user")

        await command_counter(owner.id, cmd_id, "user", server_id=server_id, value=0)

        logging.info(f"{owner.name} [{owner.id}] Ran user with the parameters: [command: {command}][value1: {value1}][value2: {value2}][value3: {value3}], Allowed: {allowed}")

        if not allowed:
            return discord.Embed(title="User", description=response, color=helpers.bot_colour)

        match command.upper().strip():
            case "AI":
                match value1.upper().strip():
                    case "CLEAR":
                        await database(owner.id, "write", "ai_context", [])
                        response = "Cleared all of your AI memories."
                    case "MODEL":
                        exists, models = await async_model_exists(value2.lower())
                        if exists:
                            await database(owner.id, "write", "ai_model", value2.lower())
                            response = f"Set your default AI model to `{value2.lower()}`"
                        else:
                            response = f"""Please provide a valid model!\n\nHere are all the available models:\n`{str(models).replace("[", "").replace("]", "").replace("'", "")}`"""
                    case "RESPONSIVE":
                        current = await database(owner.id, "read", "responsive_ai")
                        await database(owner.id, "write", "responsive_ai", not current)
                        out_dat = str(not current).replace("True", "Enabled").replace("False", "Disabled")
                        response = f"Responsive AI has been {out_dat}"

                    case _:
                        response = "Please provide a command."

            case "QUEUE":
                queue_data, placeholder = await update_profile((266, 266, 266), True)
                try:
                    next_update = unix_to_time_elapsed(900 - ((time.time() - helpers.start_time) % 900))

                    rgb = (int(value1), int(value2), int(value3))
                    for col in rgb:
                        if col > 255 or col < 0:
                            raise(ValueError) # This will exit
                        
                    add = True
                    cmd_tag = "user.queue" # Log it as a queue event

                    admin = await database(owner.id, "read", "admin")

                    if not admin:
                        user_history = await database(owner.id, "read", "command_history")
                        for command in user_history[:200]: # Scan last 200
                            if command["command"] == "user.queue": # Internal logging
                                if command["time"] + 7200 > time.time():
                                    last_ran = command["time"]
                                    add = False
                                    break
                
                    if add:
                        pos = 0 if admin > 2 else -1 # First if theyre an admin of lvl2, otherwise just append it
                        queue_data, position = await update_profile(rgb, True, pos)
                        
                        update_in = unix_to_time_elapsed((900 - ((time.time() - helpers.start_time) % 900)) + (900 * (position - 1 if  position > 0 else 0)))

                        response = f"Your colour has been appended to the queue, you are in position `{position}`.\nThe next profile update is in `{next_update}`.\nYou will see your colour in `{update_in}`"

                        current_list = " ".join(map(str, queue_data[:50]))

                        response = f"{response}\n\nThe next 50 colours are:\n`{current_list}`"
                    else:
                        time_until = unix_to_time_elapsed(last_ran + 7200 - time.time())
                        response = f"You have queued a colour too soon, please wait `{time_until}` before you queue a colour."
                except:
                    response = f"Enter a valid RGB code, formatted `#user queue R G B`\nThe next profile update is in `{next_update}`."
                    queue_data = ["Nothing here..."] if not queue_data else queue_data
                    current_list = " ".join(map(str, queue_data[:50]))
                    response = f"{response}\n\nThe next 50 colours are:\n`{current_list}`"
            case _:
                db_val = await database(owner.id, "read", "all")
                
                ai_model = db_val["ai_model"]
                responsive_ai = str(db_val["responsive_ai"]).replace("True", "Enabled").replace("False", "Disabled")

                r1 = helpers.command_text["user"]["text1"]
                r2 = helpers.command_text["user"]["text2"].replace("AIRESPONSIVE", responsive_ai).replace("AIMODEL", ai_model)

                embed = discord.Embed(title="User", description=r1, color=helpers.bot_colour)
                embed.add_field(name="Commands", value=r2, inline=False)
                return embed
        return discord.Embed(title="User", description=response, color=helpers.bot_colour)
    finally:
        await command_counter(owner.id, cmd_id, cmd_tag, False)