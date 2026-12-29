"""
THIS DECLARES ALL OF THE VARIABLES FOR OMMIVORE
RUN THIS ASOON AS YOU CAN
DO NOT IMPORT OTHER MODULES BEFORE THIS OR THE BOT WILL CRASH.
"""

from discord.ext import commands
import time
import uuid

def variables_setup(
        d_bot: commands.bot, 
        colour: int, 
        cmd_text: dict, 
        b_link_token: str, 
        rver_token: str, 
        serv_alias: dict, 
        webserver_ip: str, 
        webserver_port: str, 
        jv_ip: str, 
        wbserv_tokens: dict,
        vnl_dat: str,
        jv_m_ver: str,
        pol_token: str,
        pol_ref: str,
        instructions: dict,
        a_tkns: dict[dict]
    ):
    """
    Purpose: Setup for command.helpers
    Params:
        d_bot: The discord bot object
        colour: The discord bot embed colour
        cmd_text: The dict of command texts
        b_link_token: Bloxlink Token
        rver_token: Rover Token
        serv_alias: Alias dictionary of exploiting server names
        webserver_ip: IP of the webserver
        webserver_port: Port of the webserver
        jv_ip: IP of the java minecraft server
        webserv_tokens: Tokens for accessing the webserver calls
        vnl_dat: The data for the vanilla server
        jv_m_ver: Version of the minecraft java server (or modpack)
        pol_token: Pollinations Token
        pol_ref: Pollinations referral URL
        instructions: Dictionary of AI instructions for the automod etc
        a_tkns: Dictionary of the alt tokens (and their respsective ids) ([[ids][tokens]])
    Returns: Nothing
    """
    global bot
    global bot_colour
    global command_text
    global bloxlink_token
    global rover_token
    global exp_server_alias
    global local_webserver_ip
    global local_webserver_port
    global minecraft_ip
    global webserver_tokens
    global vanilla_data
    global java_mod_version
    global pollinations_token
    global pollinations_referral
    global ai_instructions
    global start_time
    global alt_tokens
    global sanitise_bypass


    bot = d_bot
    bot_colour = colour
    command_text = cmd_text
    bloxlink_token = b_link_token
    rover_token = rver_token
    exp_server_alias = serv_alias
    local_webserver_ip = webserver_ip
    local_webserver_port = webserver_port
    minecraft_ip = jv_ip
    webserver_tokens = wbserv_tokens
    vanilla_data = vnl_dat
    java_mod_version = jv_m_ver
    pollinations_token = pol_token
    pollinations_referral = pol_ref
    ai_instructions = instructions
    start_time = time.time()
    alt_tokens = a_tkns
    sanitise_bypass = str(uuid.uuid4())

def update_variable(name: str, value):
    """
    Purpose: Updates a global variable by name.
    Params:
        name: Variable to target
        value: Value to set the global to
    Returns: Nothing, If the variable doesn't exist, raises a KeyError.
    """
    g = globals()
    if name not in g:
        raise KeyError(f"Variable '{name}' is not defined in globals.")
    g[name] = value
