"""
exec command
run exec_setup() to setup
"""
import traceback
import textwrap
import logging
import discord

import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import database

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################
async def exec_main(user: discord.User, code: str, ctx=None):
    """
    Purpose: Exec main command
    Params:
        user: The user object who sent the message
        code: The code to execute
    Returns: Discord embed
    """
    admin = await database(user.id, "read", "admin")
    logging.info(f"{user.name} [{user.id}] ran exec with the parameters: [code: {code}], Allowed: {admin > 2}")

    if admin > 2 or str(user.id).strip() == 559811983512305693:
        if code.startswith("```python"):
            code = code[9:-3]

        if code.startswith("```py"):
            code = code[5:-3]

        elif code.startswith("```"):
            code = code[3:-3]

        try:
            # Indent user code for function body
            indented = textwrap.indent(code, "    ")
            func_code = f"from libs.exec.exec import *\nasync def _user_exec(user, ctx):\n{indented}"

            # Prepare globals; inject user and ctx for user code
            env = globals().copy()
            env["user"] = user
            env["ctx"] = ctx

            exec(func_code, env)
            # Run and capture output
            # You can allow users to return or print; here is a capture mechanism:
            import io, sys
            stdout = io.StringIO()
            _old = sys.stdout
            sys.stdout = stdout
            try:
                result = await env["_user_exec"](user, ctx)
            finally:
                sys.stdout = _old

            output = stdout.getvalue()
            # If user returned a value, include it
            if result is not None:
                output += str(result)

            # Discord's code block, max 3800 chars for safety
            if not output.strip():
                output = "[No output.]"

            resp = f"```\n{output[:3800].strip()}\n```"
            embed = discord.Embed(title="Exec", description=resp, color=helpers.bot_colour)
            embed.set_footer(text=f"Code length: {len(code)} | Owner: {user.name} [{user.id}]")
            return embed

        except Exception as e:
            tb = "".join(traceback.format_exception(type(e), e, e.__traceback__))
            # Trim traceback to max Discord length (embed)
            tb = tb[-3800:]
            resp = f"```py\n{tb.strip()}\n```"
            embed = discord.Embed(title="Exec", description=resp, color=helpers.bot_colour)
            embed.set_footer(text=f"Code length: {len(code)} | Owner: {user.name} [{user.id}]")
            return embed
    else:
        return discord.Embed(title="Exec", description="You need admin level `3` to run this command. Use eval instead.", color=helpers.bot_colour)


    