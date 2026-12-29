"""
Admin command
"""
import threading
import discord
import logging
import uuid
import json
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import command_counter, database
from libs.command.helpers import all_command_names, restart_bot, load_commands
import libs.util.variables as helpers
from libs.util.utils import safe_eval_list

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# No guild check here, the bot should be able to run this command when possible as its for upkeep
async def admin_main(sender: discord.User, command: str, user: str = None, value: str = "", value_int: str = "", value_str: str = ""):
    """
    Purpose: Admin main command
    Params:
        sender: The user object of the person who sent the boject
        command: The target command to run
        user: The target user to run the command on
        value: The value to send
    Returns: Discord embed with output
    """
    cmd_id = int(uuid.uuid4().int)
    val_o = value
    should_restart = False
    try:
        user_name = user.name if user else "None"  # Handle None case safely
        user_id = user.id if user else "None"  # Handle None case safely
    except:
        user_name = "None"
        user_id = "None"
        
    is_admin = await database(sender.id, "read", "admin", value=0)
    scan_perm = await database(sender.id, "read", "scan_permission")
    if not is_admin and not scan_perm and str(sender.id) != "559811983512305693" : # My ID is here so i cant be locked out
        text = f"""{sender.mention}, You are not a bot admin!

You do NOT need this for server moderation. It is an internal command for debugging."""
        embed = discord.Embed(title="Admin", description=text, color=helpers.bot_colour)
        logging.info(f"{sender.name} [{sender.id}] Ran admin with the parameters: [command: {command}][user: {user_name} [{user_id}][value: {value}], The command was cancelled as they were not admin.")
        await command_counter(sender.id, cmd_id, "admin", False, server_id="DMs", )
        return embed
    
    logging.info(f"{sender.name} [{sender.id}] Ran admin with the parameters: [command: {command}][user: {user_name} [{user_id}]][value: {value}]")

    try:
        user_temp = user.replace("<", "").replace(">", "").replace("@", "")
        user = await helpers.bot.fetch_user(user_temp)
    except:
        user = user

    commands = all_command_names()

    match command.upper():

        case "BAN":
            if is_admin > 1:
                try:
                    if value.lower() not in commands and value.lower() != "all":
                        text = discord.Embed(title="Admin", description="Please make sure that you are banning from a valid command, run #admin for more info", color=helpers.bot_colour)
                        return text

                    old = await database(user.id, "read", "bans")
                    old.append(value)
                    await database(user.id, "write", f"bans", old)

                    text = f"{user.mention} was banned from {value}"
                except:
                    text = "User was not found, or there was an error!"
            else:
                text = f"You need an admin permission level of `2` to run this!"

        case "UNBAN":
            if is_admin > 1:
                try:
                    if value.lower() not in commands and value.lower() != "all":
                        text = discord.Embed(title="Admin", description="Please make sure that you are unbanning from a valid command, run #admin for more info", color=helpers.bot_colour)
                        return text

                    old = await database(user.id, "read", "bans")
                    old.remove(value)
                    await database(user.id, "write", f"bans", old)

                    text = f"{user.mention} was unbanned from {value}"
                except:
                    text = "User was not found, or there was an error!"
            else:
                text = f"You need an admin permission level of `2` to run this!"

        case "ADMIN": 
            if str(sender.id) == "559811983512305693" or is_admin > 2: # Again, id here so i cant be locked out, admin is a core function to management
                try:
                    await database(user.id, "write", "admin", int(value))
                    text = f"{user.mention} has been given admin of level `{value}`."
                except:
                    text = "Make sure you give a valid value for setting admin (an integer (or float if your feeling silly))"
            else:
                text = "You need an admin permission level of `3` to run this"

        case "SCAN":
            if is_admin > 1:
                try:
                    state = await database(user.id, "READ", "scan_permission")
                    state = not state
                    await database(user.id, "WRITE", "scan_permission", state)
                    text = f"{'Gave' if state else 'Removed'} {user.mention} Scan Permissions."
                except:
                    text = "Make sure you provide a target user"
            else:
                text = "You need an admin permission level of `2` to run this"

        case "SYNC":
            if is_admin > 2:
                await helpers.bot.tree.sync()
                text = "Bot tree synced"
            else:
                text = "You need an admin permission level of `3` to run this"

        case "RELOAD":
            if is_admin > 2:
                if user is None:
                    await load_commands(helpers.bot)
                    text = "Reloaded commands!"
                else:
                    cmd_names = all_command_names()
                    cmd_names.remove("all")

                    if user in cmd_names: # User is a cog in this case due to logic at the top
                        await load_commands(helpers.bot, user)
                        text = f"Reloaded {user}!"
                    else:
                        text = f"No cog called {user} found"
            else:
                text = "You need an admin permission level of `3` to run this"

        case "RESTART":
            if is_admin > 2:
                text = "Restarting in 3 seconds."
                embed = discord.Embed(title="Admin", description=text, color=helpers.bot_colour)
                embed.set_footer(text=f"Command: {command} | User: {user_name} [{user_id}] | Value: {val_o} | Owner: {sender.name} [{sender.id}]")
                should_restart = True
            else:
                text = "You need an admin permission level of `3` to run this"
                
        case "DATABASE":
            if is_admin > 0:
                value = await database(user.id, "read", value)
                if val_o.lower() == "all":
                    value["ai_context"] = f"Removed to keep under char limit, run `database {user.id} ai_context` to see this."
                    value["exploit_server_history"] = f"Removed to keep under char limit, run `database {user.id} exploit_server_history` to see this."
                    value["command_history"] = f"Removed to keep under char limit, run `database {user.id} command_history` to see this."
                value = str(json.dumps(value, indent=4))[:3800] # Still enforce a hard limit for the above values
                text = f"""```json
{value}
```"""
            else:
                text = "You need an admin permission level of `1` to run this"
        case "DATABASE_W":
            if is_admin > 1:
                loc = value.rfind("_")
                if loc == -1:
                    text = discord.Embed(title="Admin", description="Format this correctly, or you WILL mess the database up; `value_value2` is the formatting, run #admin for more info", color=helpers.bot_colour)
                    return text
                
                value1 = value[:loc]
                value2 = value[loc+1:]

                try:
                    # check if the value exists to stop people from being an idiot
                    r = await database(user.id, "read", value1)
                except:
                    text = discord.Embed(title="Admin", description=f"Make sure that the value actually EXISTS in the database, run `#admin database {user.id} all` to see the values for this user.", color=helpers.bot_colour)
                    return text

                # Try converting to a list
                var = safe_eval_list(value2)
                if var:
                    value2 = var
                
                # Try converting to an integer
                try:
                    value2 = int(value2.strip())
                except ValueError:
                    pass

                if value1.upper() == "ADMIN" and str(sender.id) != "559811983512305693" :
                    text = discord.Embed(title="Admin", description="You aren't hermivore, stop trying to mess with admin", color=helpers.bot_colour)
                    return text
                
                await database(user.id, "write", value1, value2)

                text = f"Successfully set `{value1}` to `{value2}`"
            else:
                text = f"You need an admin permission level of `2` to run this!"

        case _:
            command_out = str(commands).replace("[", "").replace("]", "").replace("'", "")

            text1 = helpers.command_text["admin"]["one"].replace("ISADMIN", str(is_admin) if is_admin > 0 else str("0 [SCANNING PERMISSIONS GRANTED]"))
            
            text2 = helpers.command_text["admin"]["two"]

            text1 = f"{text1}\n{'-'*60}\n### Commands\n{text2}" # Avoid char limit issues
            
            text3 = helpers.command_text["admin"]["three"].replace("COMMANDOUT", command_out)

            embed = discord.Embed(title="Admin", description=text1, color=helpers.bot_colour)
            embed.add_field(name="Active Commands:", value=text3, inline=False)
            embed.set_footer(text=f"Command: {command} | User: {user} | Value: {value}")
            return embed
    embed = discord.Embed(title="Admin", description=text, color=helpers.bot_colour)
    embed.set_footer(text=f"Command: {command} | User: {user_name} [{user_id}] | Value: {val_o} | Owner: {sender.name} [{sender.id}]")
    try:
        await command_counter(sender.id, cmd_id, "admin", False)
        return embed
    finally:
        try:
            if should_restart:
                threading.Thread(target=restart_bot, daemon=True).start()
        except:
            pass