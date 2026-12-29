from discord.ext import commands
import logging
import discord
import random
import urllib

import os
import sys
sys.path.append(os.getcwd())

from libs.util.ai import message_automod
from libs.command.helpers import all_command_names
from libs.util.utils import async_get_request
from libs.database.database import database
import libs.util.variables as variables

# Load the askai command for on_message reply handling
from cogs.askai import AskAI

class OnEvent(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # region On Message
    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author == self.bot.user:
            return

        ctx = await self.bot.get_context(message)
        message_content = message.content.strip()
        mention_str = f"<@{self.bot.user.id}>"

        # Logging info
        try:
            msg_gld_id = message.guild.id
            msg_gld_nm = message.guild.name
            msg_ch_id = message.channel.id
            msg_ch_nm = message.channel.name
            auth_perm_admin = message.author.guild_permissions.administrator
            server_config = await database("server", "read", "all", serverid=msg_gld_id)
            channel = server_config["channel"]
        except:
            msg_gld_id = msg_ch_id = msg_gld_nm = msg_ch_nm = None
            channel = None
            auth_perm_admin = False
            server_config = {}

        logging.debug(f"{message.author.name} [{message.author.id}] : [{msg_gld_nm}][{msg_ch_nm}] : {message_content}")

        user_cfg = await database(message.author.id, "read", "all")

        all_commands = tuple(all_command_names())
        
        # Core logic
        bot_reply = False
        bot_mention_start = message_content.startswith(mention_str)
        random_ai = False

        if msg_gld_id and server_config.get("random_ai", 0):
            random_ai = random.uniform(0, 100) < server_config.get("random_ai", 0)

        if message.reference:
            try:
                replied = await message.channel.fetch_message(message.reference.message_id)
                if replied.author.id == self.bot.user.id:
                    bot_reply = True
            except:
                pass

        triggered = (
            message_content.startswith(("#", "~"))
            or bot_mention_start
            or bot_reply
            or random_ai
        )

        if triggered:
            # region AI
            # Handle bot mention
            mention_pos = message_content.find(mention_str)
            stripped_message = message_content[mention_pos + len(mention_str):].strip() if mention_pos != -1 else ""

            if mention_pos != -1 and not stripped_message.startswith(all_commands) and (bot_reply or bot_mention_start):
                await AskAI.askai_prefix(self, ctx, content=stripped_message)
                return

            if not message_content.startswith(all_commands) and (bot_reply or bot_mention_start):
                if user_cfg.get("responsive_ai"):
                    await AskAI.askai_prefix(self, ctx, content=message_content)
                return
            
            if not message_content.startswith(all_commands) and random_ai:
                message_content = f"sysrand: \n{message_content}"
                await AskAI.askai_prefix(self, ctx, content=message_content)
                return


            # Command channel enforcement
            if channel and msg_ch_id != channel:
                cmd_name = message_content.split(" ")[0].lstrip("#~").replace(mention_str, "")
                is_admin = auth_perm_admin or await database(message.author.id, "read", "admin")
                if cmd_name in all_commands:
                    if is_admin:
                        if ctx.valid:
                            await self.bot.process_commands(message)
                    else:
                        embed = discord.Embed(
                            title="Ommivore",
                            description=f"Commands are disabled here, use them in <#{channel}>",
                            color=variables.bot_colour,
                        )
                        await message.reply(embed=embed)
                return

            # region process command
            # Process valid commands normally
            if ctx.valid:
                await self.bot.process_commands(message)
            return

        # Mention only (non-command): show help
        if mention_str in message_content and not bot_mention_start:
            try:
                if channel:
                    desc = f"Hey, I'm {self.bot.user.mention}, Please use `#help` in <#{channel}> for more information!"
                else:
                    desc = f"Hey, I'm {self.bot.user.mention}, Please use `#help` for more information!"
            except:
                desc = f"Hey, I'm {self.bot.user.mention}, Please use `#help` for more information!"

            embed = discord.Embed(title="Ommivore", description=desc, color=variables.bot_colour)
            await message.reply(embed=embed)

        # region Easter Eggs
        eastereggs_enabled = server_config.get("eastereggs", True)
        cat_chance = server_config.get("cat_chance", 0.01)
        seal_chance = server_config.get("seal_chance", 0.01)

        if eastereggs_enabled:
            # Cat
            if random.uniform(0, 100) < cat_chance:
                try:
                    if random.choice([True, False]):
                        r = await async_get_request("https://api.thecatapi.com/v1/images/search")
                        url = r.json()[0]["url"]
                    else:
                        sanitized = message_content.replace("&", "and").replace("?", "question mark")
                        r = await async_get_request(f"https://cataas.com/cat/says/{urllib.parse.quote(sanitized)}?json=True")
                        url = r.json()["url"]

                    embed = discord.Embed(title="CAT!!!", color=variables.bot_colour)
                    embed.set_image(url=url)
                    embed.set_footer(text=url)
                    await message.reply(embed=embed)
                except Exception as e:
                    logging.warning(f"Cat error: {e}")

            # Seal
            if random.uniform(0, 100) < seal_chance:
                rand = f"{random.randint(1, 83):04}"
                url = f"https://focabot.github.io/random-seal/seals/{rand}.jpg"
                embed = discord.Embed(title="SEAL!!!", color=variables.bot_colour)
                embed.set_image(url=url)
                await message.reply(embed=embed)

        # region Auto mod handle
        try:
            enabled = server_config.get("automod", False)
            if enabled:
                allow, reason = await message_automod(message.content, enable=True)
                if not allow:
                    embed = discord.Embed(
                        title="AutoMod",
                        description=f"{message.author.mention}, Your message was deleted for: `{reason}`",
                        color=variables.bot_colour
                    )
                    embed.set_footer(text="Powered by Llama-Guard 3.")
                    await message.reply(embed=embed)
                    await message.delete()
        except:
            pass  # Automod disabled

    # region Logger
    @commands.Cog.listener()
    async def on_socket_update(self, resp):
        logging.info(resp)

    @commands.Cog.listener()
    async def on_command_error(self, ctx, error):
        internal_error = False
        response = ""
        match error:
            case commands.MissingRequiredArgument(param=param):
                response = f"You are missing an argument: `{param.name}`."
            
            case commands.BadArgument():
                response = "I couldn't understand one of your arguments."
            
            case commands.UserNotFound():
                response = "I couldn't find that user."
            
            case commands.MissingPermissions(missing=perms):
                response = f"You're missing permissions: {', '.join(perms)}"
            
            case commands.BotMissingPermissions(missing=perms):
                response = f"I'm missing permissions: {', '.join(perms)}"
            
            case commands.CommandNotFound():
                return
            
            case discord.errors.NotFound:
                return
            
            case commands.errors.MessageNotFound:
                return
            
            case _:
                response = "An unexpected error occured!\nContact <@559811983512305693> with reproduction steps!"
                internal_error = True

        if response:
            embed = discord.Embed(title="Error", description=response, colour=variables.bot_colour)
            try:
                await ctx.reply(embed=embed)
            except:
                await ctx.send(embed=embed)

        if internal_error:
            raise error

async def setup(bot: commands.Bot):
    await bot.add_cog(OnEvent(bot))