"""
? command

"""
import logging
import discord
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import command_counter, check_state
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################
"""
    Purpose: 
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in

    Returns: Discord embed
    """
    