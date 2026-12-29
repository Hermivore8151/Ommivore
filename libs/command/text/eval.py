"""
eval command
run eval_setup() to setup
"""
import logging
import discord
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import check_state, command_counter, database
from libs.util.code_eval import async_run_code_complete
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def eval_main(user: discord.User, server: discord.Guild, code: str, pip_imports: str = ""):
    """
    Purpose: Runs the provided code inside a docker container
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        code: The code to execute
        pip_imports: The imports to load, passed as "import1, import2"
    Returns: Discord embed
    """
    try:
        cmd_id = int(uuid.uuid4().int)
        try:
            server_id = server.id
        except:
            server_id = None

        allowed, response = await check_state(user.id, server_id, "eval")
        logging.info(f"{user.name} [{user.id}] Ran Eval with the parameters: [Code: {code}], \n\nAllowed: {allowed}")

        await command_counter(user.id, cmd_id, "eval", server_id=server_id)

        if not allowed:
            text = discord.Embed(title="Evaluate", description=response, color=helpers.bot_colour)
            return text
        
        admin = await database(user.id, "READ", "admin")

        code=code.strip()

        if admin and code.strip().startswith("imports=") and not pip_imports:
            lines = code.strip().splitlines()
            pip_imports = lines[0].replace("imports=", "").strip().strip('"')
            code = "\n".join(lines[1:])

        if code.startswith("```python"):
            code = code[9:-3]

        if code.startswith("```py"):
            code = code[5:-3]

        elif code.startswith("```"):
            code = code[3:-3]

        if admin > 1:
            response, time_taken = await async_run_code_complete(code, cpu=4, memory=1000, network="bridge", pip_imports=pip_imports)
        else:
            response, time_taken = await async_run_code_complete(code, cpu=0.1, memory=100, network="none", pip_imports=pip_imports)

        response = f"""Response: 
```
{response[:3800]}
```"""

        embed = discord.Embed(title="Evaluate", description=response, color=helpers.bot_colour)
        embed.set_footer(text=f"Time Taken: {round(time_taken, 2)} seconds. | Code: length was {len(code)} Chars | Owner: {user.name} [{user.id}]")

        logging.debug(f"Eval ran by {user.name} [{user.id}] returned: {response}")
        return embed
    
    finally:
        await command_counter(user.id, cmd_id, "eval", False)