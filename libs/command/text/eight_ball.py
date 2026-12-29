"""
8Ball command
run eight_ball_setup() to setup
"""
import discord
import logging
import random
import uuid
import sys
import os

sys.path.append(os.getcwd())

import libs.util.variables as helpers
from libs.database.database import check_state, command_counter

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def eight_ball_main(user: discord.User, server: discord.Guild, question: str):
    """
    Purpose: Responds with a random 8ball response
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        question: The question to be asked
    Returns: Discord embed
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(user.id, server_id, "eight_ball")

        logging.info(f"{user.name} [{user.id}]Ran 8ball with the parameters: [question: {question}], Allowed: {allowed}")

        await command_counter(user.id, cmd_id, "eight_ball", server_id=server_id, value=0)

        if not allowed:
            embed = discord.Embed(title="8Ball", description=response, color=helpers.bot_colour)
            return embed
        
        responses = ["It is certain", "It is decidedly so", "Without a doubt", "Yes definitely", "You may rely on it", "As I see it, yes", "Most likely", "Outlook good", "Yes", "Signs point to yes", "Reply hazy, try again", "Ask again later", "Better not tell you now", "Cannot predict now", "Concentrate and ask again", "Don't count on it", "My reply is no", "My sources say no", "Outlook not so good", "Very Doubtful"]
        if question.strip() == "":
            text = random.choice(responses)
            question = "N/A"
        else:
            text = f"> `{question}`\n{random.choice(responses)}"

        embed = discord.Embed(title="8Ball", description=text, color=helpers.bot_colour)
        embed.set_footer(text=f"Question: {question} | Owner: {user.mention}")

        logging.debug(f"8ball ran by {user.name} [{user.id}] ran with the question {question} returned {text}")
                    
        return embed
    finally:
        await command_counter(user.id, cmd_id, "eight_ball", False)