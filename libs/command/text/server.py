"""
server command
No Setup Required
"""
import logging
import discord
import asyncio
import uuid
import sys
import os
import re

sys.path.append(os.getcwd())

from libs.command.helpers import all_command_names, permission, make_paginator, get_user, FakeUser
from libs.database.database import check_state, command_counter, database
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

# Server command
async def server_main(owner: discord.User, server: discord.Guild, command: str = "", value: str = ""):
    """
    Purpose: Server command for altering server configurations
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        command: The command to run within server
        value: Arguments to pass to the command ran
    Returns: Discord embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        value = value.split()

        try:
            user = await helpers.bot.fetch_user(value[0].replace("<@", "").replace(">", "").replace("!", ""))
            value.remove(value[0])
        except:
            user = None

        user_name = user.name if user else "None"  # Handle None case safely
        user_id = user.id if user else "None"  # Handle None case safely
        internal_admin = await database(owner.id, "READ", "admin")
        server_admin = await permission(owner)
        is_admin = server_admin["moderator"] or internal_admin

        allowed, response = await check_state(owner.id, server_id, "server")

        if not allowed:
            allowed = is_admin # Fallback to prevent softlocking

        logging.info(f"{owner.name} [{owner.id}] Ran server with the parameters: [command: {command}][value: {value}][user: {user_name} [{user_id}]], Allowed: {allowed}")

        await command_counter(owner.id, cmd_id, "server", server_id=server_id)

        if not allowed:
            response = discord.Embed(title="Server", description=response, color=helpers.bot_colour)
            return response, discord.ui.View()
        
        if not is_admin:
            is_admin = await database(owner.id, "read", "admin") # Use admin override incase someone doesnt know how to use the bot
        
        if not is_admin:
            response = discord.Embed(title="Server", description="You are not a server moderator, you can't run this!", color=helpers.bot_colour)
            return response, discord.ui.View()
        
        commands = all_command_names()
        
        match command.upper().strip():
            # region INT. MODERATION
            case "DISABLE":
                try:
                    if value[0].lower() not in commands and value[0].lower() != "all":
                        text = discord.Embed(title="Server", description="Please make sure that you are disabling a valid command, run #server for more info", color=helpers.bot_colour)
                        return text, discord.ui.View()
                    
                    c_disabled = await database("server", "read", "disabled", serverid=server_id)
                    c_disabled.append(value[0])
                    await database("server", "write", "disabled", c_disabled, serverid=server_id)

                    text = f"`{value[0]}` Has been disabled."
                    
                except:
                    text = "Command was not found, or there was an error!"

            case "ENABLE":
                try:
                    if value[0].lower() not in commands and value[0].lower() != "all":
                        text = discord.Embed(title="Server", description="Please make sure that you are enabling a valid command, run #server for more info", color=helpers.bot_colour)
                        return text, discord.ui.View()
                    
                    c_disabled = await database("server", "read", "disabled", serverid=server_id)
                    c_disabled.remove(value[0])
                    await database("server", "write", "disabled", c_disabled, serverid=server_id)

                    text = f"`{value[0]}` Has been enabled."
                    
                except:
                    text = "Command was not found, or there was an error!"

            case "BAN":
                if user is None:
                    return discord.Embed(title="Server", description="Please provide a user. Run #server for more info.", color=helpers.bot_colour), discord.ui.View()

                if value[0].lower() not in commands and value[0].lower() != "all":
                    return discord.Embed(title="Server", description="Please make sure you are banning a valid command. Run #server for more info.", color=helpers.bot_colour), discord.ui.View()
                
                c_ban = await database(user.id, "read", "bans", serverid=server_id)
                c_ban.append(value[0])
                await database(user.id, "write", "bans", c_ban, serverid=server_id)

                text = f"{user.mention} has been banned from `{value[0]}`."

            case "UNBAN":
                if user is None:
                    return discord.Embed(title="Server", description="Please provide a user. Run #server for more info.", color=helpers.bot_colour), discord.ui.View()

                if value[0].lower() not in commands and value[0].lower() != "all":
                    return discord.Embed(title="Server", description="Please make sure you are unbanning a valid command. Run #server for more info.", color=helpers.bot_colour), discord.ui.View()
                
                c_ban = await database(user.id, "read", "bans", serverid=server_id)
                c_ban.remove(value[0])
                await database(user.id, "write", "bans", c_ban, serverid=server_id)

                text = f"{user.mention} has been unbanned from `{value[0]}`."
            
            # region CHANNEL PREFERENCES
            case "CHANNEL":
                try:
                    string = ""
                    if value[0].startswith(tuple("123456790#<")):
                        for obj in value[0]:
                            # Construct the channel ID incase its passed as #id rather than id
                            try:
                                string += str(int(obj))
                            except:
                                pass
                        await database("server", "write", "channel", int(string), serverid=server_id)
                        text = f"Set the bot channel to <#{string}>"
                    else:
                        match value[0].upper():
                            case "testing":
                                pass
                            # region MEMEMEMEMEMEMEME
                except Exception as e:
                    text = f"There was an error, {e}"
            
            # region AI HANDLING
            case "AI":
                if "RESPONSIVE" in value[0].upper():
                    try:
                        num = int(value[1])
                        await database("server", "write", "random_ai", num, serverid=server_id)
                        text = f"Successfully set the chance of response to `{num}%`"
                    except Exception as e:
                        text = f"Format the command as #server `ai responsive (chance)` {e}"
            
            # region EASTEREGG HANDLING
            case "EASTEREGG":
                try:
                    v1 = value[0]
                    if not (v1.upper() in ["DISABLE", "ENABLE"]):
                        v2 = value[1]
                except:
                    text = "Pass 2 parameters."
                    return discord.Embed(title="Server", description=text, colour=helpers.bot_colour), discord.ui.View()
                match v1.upper():
                    case "CAT":
                        try:
                            await database("server", "write", "cat_chance", float(v2), serverid=server_id)
                            text = f"Set the chance for cats to {v2}%"
                        except:
                            text = "Make sure that you provide an float!"

                    case "SEAL":
                        try:
                            await database("server", "write", "seal_chance", float(v2), serverid=server_id)
                            text = f"Set the chance for seal to {v2}%"
                        except:
                            text = "Make sure that you provide an float!"

                    case "DISABLE":
                        try:
                            await database("server", "write", "eastereggs", False, serverid=server_id)
                            text = "Eastereggs have been disabled."
                        except Exception as e:
                            text = f"There was an error, {e}"

                    case "ENABLE":
                        try:
                            await database("server", "write", "eastereggs", True, serverid=server_id)
                            text = "Eastereggs have been enabled."
                        except Exception as e:
                            text = f"There was an error, {e}"

                    case _:
                        text = "Easteregg not found"

            # region FAQ [FIX ME]     
            case "FAQ":
                return discord.Embed(title="Meow", description="Borke", color=helpers.bot_colour)
                try:
                    await database("server", "read", "faq", serverid=server_id)
                except:
                    await database("server", "write", "faq", [], serverid=server_id) # This value was added later on the database, so this check is to update the database of servers that need it

                try:
                    faq = await database("server", "read", "faq", serverid=server_id)
                    match value[0].upper():
                        case "OUTPUT" | "OUT" | "DISPLAY" | "PRINT":
                            return faq
                        case "ADD":
                            try:
                                value_2 = value[2]
                            except:
                                value_2 = None
                            faq.append([value[1], value_2])
                            text = f"Added faq with information {value[1]} and (image)[{value[2]}] No. {faq_pos + 1}"
                        
                        case "REMOVE" | "SUB" | "SUBTRACT":
                            try:
                                faq_pos = int(value[1]) - 1
                            except:
                                return discord.Embed(title="Server", description="Please enter the position of the FAQ text", color=helpers.bot_colour)
                            faq.pop(faq_pos)
                            text = f"Removed faq No. {faq_pos + 1}"

                    await database("server", "write", "faq", faq, serverid=server_id)

                except Exception as e:
                    text = "Make sure you are passing in paremeters for FAQ properly. Remove can take the position (integer)."

            # region LOGS
            case "LOGS":
                dat = await database("server", "read", "all", serverid=server_id)
                ops = {
                    "BAN": dat["bans"],
                    "MUTE": dat["mutes"],
                    "KICK": dat["kicks"],
                    "WARN": dat["warns"],
                    "PURGE": dat["purges"]
                }

                targetting_user = False
                from_user = False

                try:
                    if user:
                        targetting_user = True
                    elif value[0].upper() == "BY":
                        try:
                            match = re.match(r"<@!?(\d+)>", value[1])
                            if match:
                                value[1] = int(match.group(1))
                            else:
                                value[1] = int(value[1])  # fallback: maybe it was just an ID

                            user = await helpers.bot.fetch_user(value[1])

                            from_user = True
                            logging.info(from_user)
                        except Exception as e:
                            user = None
                except Exception as e:
                    logging.info(e)
                    pass

                op = value[0].upper().replace("S", "") if value else "meow" 
                logs = ops.get(op, sum(ops.values(), [])) # flatten all lists if op not matched

                # sort newest first
                logs.sort(key=lambda entry: entry["at"], reverse=True)

                if user is None:
                    # all logs
                    filtered = logs
                elif targetting_user: # only logs targetting this user (compare by ID)
                    filtered = [entry for entry in logs if entry.get("user") == user.id]
                elif from_user: # Only logs FROM this user
                    filtered = [entry for entry in logs if entry.get("by") == user.id]

                logs = filtered

                async def format_log(log):
                    try:
                        by = FakeUser(log["by"])
                        at = int(log["at"])

                        id = log.get("id", "")
                        text = f"**{log['type'].upper()}{f' `[ID: {id}]`' if id else ''}**\n> Ran by: {by.mention if by else log['by']}\n> Ran at: <t:{at}>\n"

                        target = None
                        if "user" in log:
                            target = FakeUser(log["user"])

                        match log["type"]:
                            case "ban" | "mute":
                                text += f"> Targetting {target.mention if target else log['user']}\n"
                                text += f"> Until: " + (f"<t:{int(log['until'])}>" if log["until"] > 0 else "Permanent") + "\n"
                                text += f"> For: {log['reason']}"
                                text += f"\n> Active: {log['active']}" if log.get("active", None) else ""
                                text += (f"\n> Appealable: {log['can_appeal']}" if log.get("can_appeal", None) else "")
                            case "unban" | "unmute":
                                text += f"> Targetting {target.mention if target else log['user']}"
                            case "kick" | "softban":
                                text += f"> Targetting {target.mention if target else log['user']}\n"
                                text += f"> For: {log['reason']}"
                            case "warn":
                                text += f"> Targetting {target.mention if target else log['user']}\n"
                                text += f"> For: {log['reason']}\n"
                                text += f"> Active: {log['active']}"
                            case "delwarn":
                                text += f"> Targetting {target.mention if target else log['user']}\n"
                                text += f"> With ID: {log.get('id', 'None')}" # IDs should ALWAYS be given for warns as of 29/09/25
                            case "purge":
                                if target:
                                    text += f"> Targetting {target.mention}\n"
                                text += f"> Amount: {log['amount']}"
                        return text
                    except KeyError:
                        return None

                # Run all concurrently
                out = await asyncio.gather(*(format_log(log) for log in logs))
                out = [o for o in out if o]  # filter None

                segments = [out[i:i+5] for i in range(0, len(out), 5)]
                embed, view = make_paginator(owner, segments, "Server Logs", header_text=f"Logs `[{len(out)}]`:\n", joiner="\n\n", codeblock=False)
                return embed, view
            
            case "WARNS":
                dat = await database("server", "read", "all", serverid=server_id)
                if user is None:
                    text = "Provide a user!"
                else:
                    logs = dat.get("warns", [])

                    # Only logs targeting this user and active
                    filtered = [entry for entry in logs if entry.get("user") == user.id and entry.get("active", False)]

                    # Sort newest first
                    filtered.sort(key=lambda entry: entry["at"], reverse=True)

                    async def format_log(log):
                        try:
                            by = FakeUser(log["by"])
                            at = int(log["at"])
                            id = log.get("id", "")
                            text = f"**WARN{f' `[ID: {id}]`' if id else ''}**\n"
                            text += f"> Ran by: {by.mention if by else log['by']}\n"
                            text += f"> Ran at: <t:{at}>\n"
                            text += f"> For: {log['reason']}"
                            return text
                        except KeyError:
                            return None

                    # Run all concurrently
                    out = await asyncio.gather(*(format_log(log) for log in filtered))
                    out = [o for o in out if o]  # filter None

                    # Split into pages of 5
                    segments = [out[i:i+5] for i in range(0, len(out), 5)]
                    embed, view = make_paginator(owner, segments, f"Warns", header_text=f"Warn Logs for `{user.name}` `[{len(out)}]`:\n", joiner="\n\n", codeblock=False)
                    return embed, view

            case _:
                dat = await database("server", "read", "all", serverid=server_id)

                text1 = helpers.command_text["server"]["text1"]

                text2 = helpers.command_text["server"]["text2"]
                
                text3 = helpers.command_text["server"]["text3"]

                text4 = helpers.command_text["server"]["text4"]
                
                text2 = text2.replace("DISABLEDCOMMANDS", str(dat["disabled"]).replace("[", "").replace("]", "").replace("'", ""))
                text2 = text2.replace("CHANNEL", ("<#" + str(dat["channel"]) +"> `[" + str(dat["channel"]) +"]`"))
                text2 = text2.replace("EASTEREGG", str(dat["eastereggs"]))
                text2 = text2.replace("RANDOMAI", str(dat["random_ai"]))
                
                text3 = text3.replace("CATCHANCE", str(dat["cat_chance"]))
                text3 = text3.replace("SEALCHANCE", str(dat["seal_chance"]))

                text4 = text4.replace("COMMANDLIST", str(commands).replace("[", "").replace("]", "").replace("'", ""))
                
                embed = discord.Embed(title="Server", description=text1, color=helpers.bot_colour)
                embed.add_field(name="Commands:", value=text2, inline=False)
                embed.add_field(name="Eastereggs:", value=text3, inline=False)
                embed.add_field(name="Active Commands:", value=text4, inline=False)
                embed.set_footer(text=f"Command: {command} | Value: {value} | User: {user_name} [{user_id}] | Owner: {owner.name} [{owner.id}]")
                return embed, discord.ui.View()
        embed = discord.Embed(title="Server", description=text, color=helpers.bot_colour)
        embed.set_footer(text=f"Command: {command} | Value: {value} | User: {user_name} [{user_id}] | Owner: {owner.name} [{owner.id}]")
        return embed, discord.ui.View()
    finally:
        await command_counter(owner.id, cmd_id, "server", False)