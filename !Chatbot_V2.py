############################################################################################################################################################################################################################################
# IMPORTS
############################################################################################################################################################################################################################################
import winloop
winloop.install()
from colorlog import ColoredFormatter
from discord.ext import commands
import threading
import discord
import asyncio
import logging
import time
import json
import os
############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

def setup():
    global bot, bot_token, LOGGING_LEVEL

    root_path = os.getcwd()

    LOGGING_LEVEL = logging.INFO

    # --- Colour formatter (only colours the level name) ---
    console_formatter = ColoredFormatter(
        fmt="[%(asctime)s][%(log_color)s%(levelname)s%(reset)s][%(funcName)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        log_colors={
            "DEBUG": "cyan",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold_red",
        },
    )

    # File formatter
    file_formatter = logging.Formatter(
        fmt="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(LOGGING_LEVEL)
    console_handler.setFormatter(console_formatter)

    # File handler
    try:
        file_handler = logging.FileHandler(f"{root_path}/app.log", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
    except Exception as e:
        print(f"[WARN] Could not create a logging file in {root_path}: {e}")
        file_handler = None

    # Configure root logger
    logger = logging.getLogger()
    logger.setLevel(LOGGING_LEVEL)

    # Clear existing handlers to prevent duplicates
    logger.handlers.clear()

    # Add handlers
    logger.addHandler(console_handler)
    if file_handler:
        logger.addHandler(file_handler)

    logging.info("Initialising...")

    try:
        with open("config.json", "r") as file:
            dat = json.load(file)
    except Exception as e:
        logging.fatal(f"Could not read config file: {e}")

    # Load tokens from config
    tokens = dat["tokens"]
    bot_token = tokens["bot"]
    alt_tokens = tokens["alts"]
    webserver_tokens = tokens["webserver"]
    bloxlink_token = tokens["bloxlink"]
    rover_token = tokens["rover"]
    pollinations_token = tokens["pollinations"]

    pollinations_referral = dat["pollinations_referral"]
    logging.debug("Tokens loaded")

    # Minecraft
    minecraft = dat["minecraft"]

    # Java
    #region todo: Make this into one variable like bedrock
    java = minecraft["modded"]
    minecraft_ip = java["ip"]
    java_mod_version = java["version"]

    # Vanilla
    vanilla_b = minecraft["bedrock"]
    vanilla_j = minecraft["java"]
    vanilla_data ={
        "bedrock": vanilla_b,
        "java": vanilla_j,
        "ips": {
            "bedrock": vanilla_b["ip"],
            "java": vanilla_j["ip"]
        }}
    logging.debug("Minecraft config loaded")

    # Webserver
    webserver = dat["webserver"]
    local_webserver_ip = webserver["ip"]
    local_webserver_port = webserver["port"] # Address is https://hermivore.cat when networked, 192.168.68.66:8000/ locally
    
    logging.debug("Webserver config loaded")

    with open("exp_server_alias.json", "r") as alias:
        exp_server_alias = json.load(alias)

    with open("ai_instructions.json") as instructions:
        ai_instructions = json.load(instructions)

    with open("command_text.json") as text:
        command_text = json.load(text)

    bot_colour = 0x7C59C7

    intents = discord.Intents.default()
    intents.message_content = True
    intents.members = True

    bot = commands.Bot(command_prefix=["#", "~", "<@1292910367705403393> "], intents=intents)

    docker_path = r"C:\Program Files\Docker\Docker\resources\bin"
    if docker_path not in os.environ["PATH"]:
        os.environ["PATH"] += os.pathsep + docker_path
    logging.debug("Docker path fixed")

    logging.info("Loading external modules")

    from libs.util.variables import variables_setup

    variables_setup(
        bot, 
        bot_colour, 
        command_text, 
        bloxlink_token, 
        rover_token, 
        exp_server_alias,
        local_webserver_ip, 
        local_webserver_port, 
        minecraft_ip, 
        webserver_tokens,
        vanilla_data, 
        java_mod_version,
        pollinations_token,
        pollinations_referral,
        ai_instructions,
        alt_tokens
    )

    from libs.util.files import file_watcher

    logging.info("External modules loaded")

    threading.Thread(target=file_watcher, daemon=True).start() # Start the docker file watcher
    logging.debug("Docker file watcher started")

    # Update logging level incase it got changed
    logging.basicConfig(format="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s", level=LOGGING_LEVEL)

    logging.info(f"Setup Finished")

def start():
    logging.info("Starting Bot")
    bot.remove_command("help")
    bot.run(bot_token, log_handler=None)

setup()

@bot.event
async def on_ready():
    global started
    global start_time
    global LOGGING_LEVEL

    logging.info("Loading cogs")

    from libs.command.helpers import load_commands

    await load_commands(bot)

    started = True
    start_time = time.time()

    logging.info("Finalising")

    # Sync the tree
    logging.debug("Started command tree sync")
    # await bot.tree.sync()
    logging.info("Bot Tree Synced")

    logging.info(f"Bot Started at {time.time()}")

# Avoid duplicating commands
# The great clone war of 2025.
@bot.event
async def on_message(message):
    return

start()
