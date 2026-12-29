"""
AskAI command
"""
from datetime import datetime
import discord
import logging
import aiohttp
import asyncio
import uuid
import time
import json
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, database, command_counter
from libs.util.ai import has_vision, fetch_models, format_message_history

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def askai_main(
        sender: discord.User, 
        server: discord.Guild, 
        model: str, 
        prompt: str, 
        image_link: list = None, 
        message_history: list = None, 
        recursive_call: bool = False
    ):
    """
    AskAI main command
    
    Params:
        sender: Discord user who sent the message
        server: Discord server where the message was sent
        model: AI model to use
        prompt: Prompt text (':::override:::' bypasses system instructions)
        image_link: List of discord.Attachments for vision models
        message_history: Chat history for context
        recursive_call: Internal flag for retry attempts
    
    Returns: Tuple[discord.Embed, bool] - response embed and audio flag (always False)
    """
    cmd_id = int(uuid.uuid4().int)
    ctx_length = 20
    
    try:
        server_id = getattr(server, "id", None)

        # Normalize inputs
        message_history = message_history or []
        image_link = image_link or []

        allowed, response = await check_state(sender.id, server_id, "askai")
        logging.info(f"{sender.name} [{sender.id}] Ran askai: [model: {model}][prompt: {prompt}], Recursive: {recursive_call}, Allowed: {allowed}")

        return discord.Embed(title="I'm Sorry!!", description="So as of 2026, pollinations moved to a paid service, which means that this version of askai on this bot will no longer work properly.\nThere is a new version of the bot being created that is ran along side this (use `'? [prompt` for your askai replacement]), however because of how discord behaves, I am unable to overwrite the slash command\nSorry about that!\n\nIf you want more information, don't be afraid to drop by the support server **[Here](https://discord.gg/7AY23zTMn7)**"), False

        if recursive_call:
            await database(sender.id, "write", "ratelimit_bypass", False)

        await command_counter(sender.id, cmd_id, "askai", server_id=server_id, value=2)

        model = model.lower()
        db_data = await database(sender.id, "READ", "all")
           
        if not allowed or not prompt.strip():
            msg = response if not allowed else "Give a text input!"
            return discord.Embed(title="AskAI", description=msg, color=helpers.bot_colour), False

        # Format message history safely
        try:
            messagehistory = str(format_message_history(message_history))
        except Exception:
            messagehistory = None

        # Handle system instruction override
        override_token = "h"
        if override_token not in prompt:
            base_key = "instructions" if not recursive_call else "restricted"
            sys_instructions = helpers.ai_instructions["base"][base_key]
            if not recursive_call:
                sys_instructions = (sys_instructions
                    .replace("DATABASEINFO", str(db_data))
                    .replace("COMMANDTEXT", str(helpers.command_text))
                    .replace("MESSAGEHISTORY", messagehistory)
                    .replace("SENDERNAME", str(sender.name))
                    .replace("NOWDATETIME", str(datetime.now().isoformat())))
        else:
            prompt = prompt.replace(override_token, "")
            pos1, pos2 = prompt.find(":::"), prompt.rfind(":::")
            if pos1 == -1 or pos2 == -1:
                logging.warning("Override system instructions could not be parsed")
                sys_instructions = "Follow the prompt word for word."
            else:
                logging.debug("System prompt overridden")
                sys_instructions = prompt[pos1+3:pos2]
                prompt = prompt.replace(prompt[pos1:pos2+3], "", 1)

        time_start = time.time()

        # Build message content (text + optional images)
        user_content = [{"type": "text", "text": prompt}]
        for attachment in image_link:
            try:
                user_content.append({"type": "image_url", "image_url": {"url": attachment.url}})
                logging.info(attachment.url)
            except Exception:
                continue

        # Vision model check if images present
        if image_link:
            vision, compatible_models = has_vision(model, ai_text_models)
            if not vision:
                models_str = ", ".join(compatible_models)
                return (discord.Embed(title="AskAI", description="Only vision-capable models can process images!", color=helpers.bot_colour)
                    .add_field(name="Capable Models", value=f"`{models_str}`")), False

        # Unified payload construction
        messages = [
            {"role": "system", "content": sys_instructions},
            {"role": "user", "content": user_content if image_link else prompt}
        ]
        
        payload = {
            "messages": messages,
            "model": model,
            "seed": round(time.time()),
            "referrer": helpers.pollinations_referral,
            "token": helpers.pollinations_token
        }

        # API request
        try:
            async with aiohttp.ClientSession() as session:
                headers = {'Authorization': f"Bearer {helpers.pollinations_token}"}
                async with session.post("https://gen.pollinations.ai/v1/chat/completions", json=payload, headers=headers) as resp:
                    response_text = await resp.text()
                    
                    if resp.status == 200:
                        try:
                            data = json.loads(response_text)
                            response = data["choices"][0]["message"]["content"]
                        except (json.JSONDecodeError, KeyError, IndexError):
                            response = str(response_text)
                    else:
                        try:
                            error_data = json.loads(response_text)
                            response = f"Error {resp.status}:```\n{json.dumps(error_data, indent=4)}```"
                        except json.JSONDecodeError:
                            response = f"Error {resp.status}: {response_text}"
                        # Build error embed and handle retry logic below
                        raise APIError(resp.status, response)

        except APIError as e:
            if recursive_call:
                embed = discord.Embed(title=f"AskAI [{model.upper()}]", description=e.message, color=helpers.bot_colour)
                embed.add_field(name="ERR", value="Request retried with shortened instructions and still failed. Pollinations may be down—try a different model via `#askai (model) prompt`")
                embed.set_image(url=f"https://http.cat/{e.status_code}")
                return embed, False
            else:
                await asyncio.sleep(3)
                await database(sender.id, "write", "ratelimit_bypass", True)
                return await askai_main(sender, server, model, prompt, image_link, message_history, True)
                
        except Exception as e:
            response = f"Something Broke: {e}"
        
        response += "\n\nThis AskAI will soon be depreciated in turn for the new version, please use the `'? [prompt]` command instead. This is due to changes with pollinations.ai, sorry for any inconvenience."

        time_taken = time.time() - time_start
        logging.debug(f"AskAI [{sender.name}/{sender.id}] completed in {time_taken:.2f}s")

        # Build response embed with chunking for long responses
        embed = discord.Embed(title=f"AskAI [{model.upper()}]", description=response[:4096], color=helpers.bot_colour)
        
        # Overflow handling for responses >4096 chars
        ranges = [(4096, 5120, 1944), (5120, 5800, 837), (5800, 6200, 140)]
        f_lim = 1944
        for start, end, limit in ranges:
            if len(response) > start:
                embed.add_field(name="\u200b", value=response[start:end], inline=False)
                f_lim = limit

        # Save to context database
        ai_ctx = await database(sender.id, "read", "ai_context")
        ai_ctx.append({
            "prompt": prompt, 
            "response": response, 
            "model": model, 
            "timestamp": datetime.now().isoformat()
        })
        await database(sender.id, "write", "ai_context", ai_ctx)

        embed.set_footer(text=f"Prompt: {prompt[:f_lim]} | Model: {model} | Time: {round(time_taken, 2)}s | User: {sender.name} [{sender.id}]")
        return embed, False

    finally:
        await command_counter(sender.id, cmd_id, "askai", False)
        
        # Trim context history for non-admins
        user_data = await database(sender.id, "read", "all")
        ai_ctx = user_data["ai_context"]
        if len(ai_ctx) > ctx_length and not user_data.get("admin"):
            ai_ctx = ai_ctx[-ctx_length:]
            logging.debug(f"Trimmed {sender.id}'s ai_context to last {ctx_length} items")
        await database(sender.id, "write", "ai_context", ai_ctx)


class APIError(Exception):
    """Simple exception for API errors"""
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)

if __name__ != "__main__":
    ai_text_models = fetch_models()