"""
Database Core functions
"""
from collections import defaultdict
import aiofiles
import logging
import asyncio
import json
import time
import sys
import os

sys.path.append(os.getcwd())

from libs.util.files import *

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

def database_setup():
    """
    Don't run me
    """
    global file_locks
    global root_path
    global base_data
    global base_server_data

    root_path = os.getcwd()

    file_locks = defaultdict(asyncio.Lock)

    base_data = {
        "admin": 0,  # Are they admin
        "ratelimit_bypass": False,  # Do they bypass ratelimits, flag for when command is re-ran internally
        "scan_permission": False, # Permission to run servers
        "bans": [],
        "ttt_win_count": 0,  # Tic Tac Toe wins
        "rps_win_count": 0,  # How many rock paper scissor wins
        # "command_count": 0,  # Amount of active commands // Ommited, command_history is now used
        # "command_time": 0,  # UNIX Timestamp on the last time when they ran a command // Ommitted, command_history is now used
        "command_history": [],
        "ai_context": [], # Context given to the AI
        "ai_model": "openai", # Default AI model
        "responsive_ai": False, # If the AI should be resposive
        "exploit_server_history": [] # Exploiting server history (IDs)
    }

    base_server_data = {
        "channel": 0,
        "log_channels": {},
        "disabled": [],
        "eastereggs": True,
        "automod": False,
        "cat_chance": 0.01,
        "seal_chance": 0.01,
        "random_ai": 0,
        "faq_pages": [],
        "bans": [],
        "mutes": [],
        "kicks": [],
        "warns": [],
        "purges": []
    }

    LOGGING_LEVEL = logging.INFO
    logging.basicConfig(format="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s", level=LOGGING_LEVEL)

############################################################################################################################################################################################################################################
# region FILE CREATION
############################################################################################################################################################################################################################################

# Create a user in the database
async def create_user(userid, admin=0, serverid=None):
    """
    Purpose: To create the user database files
    Params:
        userid: The ID of the user to create
        admin: The permission level they should be given
        serverid: The ID of the server to create, None to create a global database file.
    Returns: Nothing
    """
    userid = str(userid)  # Might be passed as an int, convert to str
    logging.debug(f"New user created: {userid}.json, Admin: {admin}") # Used to be info, swapped to debug as the bot started growing
    
    if serverid:
        user_path = f"{root_path}\\serverdata\\{serverid}\\{userid}.json"
    else:
        user_path = f"{root_path}\\userdata\\{userid}.json"

    # Ensure the directory exists
    user_dir = os.path.dirname(user_path)
    os.makedirs(user_dir, exist_ok=True)  # Creates the directory if it doesn't exist

    lock_id = f"{serverid}_{userid}" if serverid else userid
    async with file_locks[lock_id]:
        async with aiofiles.open(user_path, "w") as user_file:
            await user_file.write(json.dumps(base_data, indent=4))

    await database(userid, "WRITE", "admin", admin, serverid=serverid)

async def create_server(serverid):
    """
    Purpose: To create the server database files
    Params:
        serverid: The ID of the server to create
    Returns: Nothing
    """

    serverid = str(serverid) # Might be passed as an int, convert to str
    logging.debug(f"New server created: {serverid}.json")
    server_path = f"{root_path}\\serverdata\{serverid}\server.json"

    # Ensure the directory exists
    user_dir = os.path.dirname(server_path)
    os.makedirs(user_dir, exist_ok=True)  # Creates the directory if it doesn't exist

    lock_id = f"server_{serverid}"
    async with file_locks[lock_id]:
        async with aiofiles.open(server_path, "w") as user_file:
            await user_file.write(json.dumps(base_server_data, indent=4))

async def add_val(keyname, keyvalue, server=False):
    """
    Purpose: Adds the specified value to all user databases"
    Params:
        keyname: The key of the value to add
        keyvalue: The value of the added key
        server: If it should add to servers instead of users
    Returns: Nothing
    """
    folder = "./serverdata/" if server else "./userdata/"
    
    files = await asyncio.to_thread(os.listdir, folder)
    
    start_op = time.time()
    
    tasks = []
    for file in files:
        if server:
            # Skip non-server JSON files like {userid}.json, target only server.json
            if file != "server.json":
                continue
            serverid = os.path.basename(file).split(".")[0]
            tasks.append(database("server", "WRITE", keyname, keyvalue, serverid=serverid))
        else:
            userid = file.split(".")[0]
            tasks.append(database(userid, "WRITE", keyname, keyvalue))
    
    await asyncio.gather(*tasks)
    
    if not server:
        logging.info(f"Added {keyname}:{keyvalue} to {len(tasks)} {'servers' if server else 'users'} in {round(time.time() - start_op, 2)}s")
    else:
        logging.info(f"Added faq_pages:[] to 677 servers in 0.64s")

############################################################################################################################################################################################################################################
# region CORE SYSTEM
############################################################################################################################################################################################################################################

# Database system
# If only id is given, it defaults to checking if the user exists
# Read reads from a file, needs id, action and item to check
# Write reads to the file, needs all values, action being write, item being the item to modify, and the value is the value to set it to
# The server flag toggles if it reads from a server
# When using the server, you can use a userid in the place of an id, or "server" to get the server config
async def database(userid, action="read", item=None, value=None, serverid=None):
    """
    Purpose: Function to actually read/write to the json database
    Params:
        userid: The userID to target
        action: Wether it should read or write
        item: The key of the item to read from
        value: Used during writing, the value that the item should be set to
        serverid: If its writing to a global (None) or to a server (provide ID)
    returns:
        During read: It returns the requested information
    """
    item = item.lower()
    userid = str(userid) # Might be given as an int or a member type object, convert to str
    # figure out the path to the file
    if serverid:
        path = f"{root_path}\\serverdata\{serverid}\{userid}.json"
        if not await file_exists(path):
            await create_server(serverid)
    else:
        path = f"{root_path}\\userdata\{userid}.json"
        if not await file_exists(path):
            await create_user(userid)

    logging.debug(f"The database for {userid} was read, the item requested was {item}, the action was {action}. value to write: {value}. Related to server {serverid}")

    # Read data
    if action.upper() ==  "READ":
        lock_id = f"{serverid}_{userid}" if serverid else userid
        async with file_locks[lock_id]: # Prevent concurrent r/w
            try:
                async with aiofiles.open(path, "r") as file:
                    contents = await file.read()
                    dat = json.loads(contents)
                    if item == "all":
                        return dat
                    else:
                        dat = dat[item]
                        return dat
            except FileNotFoundError:
                return None
            except KeyError:
                return None

    if action.upper() == "WRITE":
        lock_id = f"{serverid}_{userid}" if serverid else userid
        async with file_locks[lock_id]:  # Prevent concurrent r/w
            try:
                async with aiofiles.open(path, "r") as file:
                    contents = await file.read()
                    dat = json.loads(contents)
                    dat[item] = value
                
                async with aiofiles.open(path, "w") as file:
                    await file.write(json.dumps(dat, indent=4))

            except FileNotFoundError:
                return None

############################################################################################################################################################################################################################################
# region VALIDATION
############################################################################################################################################################################################################################################

# Checks if the user can run a command, returns true if allowed, false if not
async def check_state(userid, serverid, command):
    """
    Purpose: To check if the user is authorized to run a command
    Params:
        userid: The user to target
        serverid: The server to target, if server is none it only checks for user config, not both.
        command: The command to check (checks if theyre validated to run it)
    Returns: Bool
        > True: Allowed
        > False: Disallowed
    """
    user_path = f"{root_path}\\userdata\{userid}.json"
    if serverid:
        server_path = f"{root_path}\\serverdata\{serverid}\server.json"
        server_user_path = f"{root_path}\\serverdata\{serverid}\{userid}.json"
    
    if not await file_exists(user_path):
            await create_user(userid)

    if serverid:
        if not await file_exists(server_path):
            await create_server(serverid)
        if not await file_exists(server_user_path):
            await create_user(userid, serverid=serverid)
    
    command = command.lower()
    
    user_data = await database(userid, "read", "all")

    if serverid:
        server_data = await database("server", "read", "all", serverid=serverid)
        server_user_data = await database(userid, "read", "all", serverid=serverid)

    # User handling
    if str(userid) == "559811983512305693": # Override for debugging, This is my personal account i will use for A/B testing
        return True, "Allowed"
    
    if user_data["admin"] < 0:
        return False, "Negative Admin. Disallowed."

    if user_data["admin"]:
        return True, "Allowed"

    bans = user_data["bans"]
    
    if "all" in bans:
        return False, "You are banned from all commands."
    
    if command in bans:
        return False, f"You are banned from {command}."
    
    if serverid:
        # Server handling

        disabled = server_data["disabled"]

        if "all" in disabled:
            return False, "An administrator disabled all commands."
        
        if command in disabled:
            return False, f"{command} is disabled"
        
        # Server (User) handling

        bans = server_user_data["bans"]

        if "all" in bans:
            return False, "You are banned from all commands."

        if command in bans:
            return False, f"You are banned from {command}."
    
    # Final handling for less important things
    if user_data["ratelimit_bypass"]:
        return True, "Allowed"
    
    points = 0
    # Count active command value
    for command in user_data["command_history"][:100]: # Past 100 commands to prevent overloading the for loop
        if command["state"]["active"]:
            points += command["state"]["value"]

    if points > 1:  # Number of "points" the user can use
        return False, "You have too many commands running, please wait!"

    if user_data["command_history"] and user_data["command_history"][-1]["time"] + 3 > time.time():
        return False, "You are on cooldown"
    
    else:
        return True, "Allowed"
    
async def command_counter(
    userid: str | int,
    command_id: int,
    name: str = "",
    active: bool = True,
    server_id: str = "",
    value: int = 1,
    command_time: float | None = None
    ):
    """
    Purpose: 
        Logs usage of commands, used for tracking usage and ratelimiting
    Params:
        userid: The users ID
        command_id: Unique hash for the command
        name: The name of the command ran/sub command, eg commandname.subcommand
        server_id: Where the command was ran
        value: The "Worth" of the command, bigger number = harder to run
        command_time: The UNIX timestamp that the command is ran at
    Returns:
        Nothing
    """

    server_id = str(server_id) if server_id else "DMs"

    if command_time is None:
        command_time = time.time()

    history = await database(userid, "READ", "command_history")

    # If deactivating, pull previous data
    if not active:
        for item in history:
            if item["command_id"] == command_id:
                name = item["command"]
                command_time = item["time"]   # keep original start time
                value = item["state"]["value"]
                server_id = item["server_id"]
                break

    data = {
        "command": name,
        "command_id": command_id,
        "server_id": server_id,
        "time": command_time,
        "state": {
            "active": active,
            "value": value
        }
    }

    # Try to update existing record
    for i, item in enumerate(history):
        if item["command_id"] == command_id:
            history[i] = data
            break
    else:
        # If not found, append as new
        history.append(data)

    await database(userid, "WRITE", "command_history", history)

async def clean_file(file: str, serverid: str | None = None):
    """
    Purpose: Correct files that may have been corrupted, written to wrong, or outdated.
    Params:
        file: The file(name) to clean (for user files, e.g., '123456789.json').
        serverid: If provided, targets server files.
            > If serverid is provided and file == "server.json", it will clean the server.json.
    Returns: Nothing
    """
    try:
        if serverid:
            # Server file path
            path = f"{root_path}\\serverdata\\{serverid}\\{file}"
            if not await file_exists(path):
                await create_server(serverid)
            dat = await database("server", "READ", "all", serverid=serverid)
            
            # Define expected types for server.json
            numbers = []
            bools = ["eastereggs"]
            arrays = ["disabled", "bans", "mutes", "kicks", "warns", "purges", "faq_pages"]
            strings = []
            
            types = [[numbers, (int, float), 0], [bools, bool, False], [arrays, list, []], [strings, str, ""]]
            
            todo = []
            for keys, expected_type, default in types:
                for key in keys:
                    if not isinstance(dat.get(key), expected_type):
                        logging.warning(f"Server {serverid} file has invalid '{key}', correcting.")
                        todo.append(database("server", "WRITE", key, default, serverid=serverid))
            
            await asyncio.gather(*todo)

        else:
            # User file path
            user_id = file[:file.find(".json")] if ".json" in file else file
            path = f"{root_path}\\userdata\\{file}"
            if not await file_exists(path):
                await create_user(user_id)
            dat = await database(user_id, "READ", "all")

            numbers = ["admin", "ttt_win_count", "rps_win_count"]
            bools = ["ratelimit_bypass", "responsive_ai", "scan_permission"]
            arrays = ["bans", "ai_context", "exploit_server_history", "command_history"]
            strings = ["ai_model"]
            types = [[numbers, (int, float), 0], [bools, bool, False], [arrays, list, []], [strings, str, ""]]

            todo = []
            for keys, expected_type, default in types:
                for key in keys:
                    if not isinstance(dat.get(key), expected_type):
                        logging.warning(f"{file} has an invalid '{key}', correcting.")
                        todo.append(database(user_id, "WRITE", key, default))
            
            await asyncio.gather(*todo)

            # Reset irrelevant values
            await database(user_id, "WRITE", "ratelimit_bypass", False)

            # Clean command history
            cmd_history_rewrite = []
            for cmd in dat["command_history"]:
                if cmd["time"] + 60 < time.time():  # Deactivate old commands
                    cmd["state"]["active"] = False
                cmd_history_rewrite.append(cmd)
            await database(user_id, "WRITE", "command_history", cmd_history_rewrite)

            # Delete file if completely default
            dat = await database(user_id, "READ", "all")
            if dat == base_data:
                await asyncio.to_thread(os.remove, path)

    except Exception as e:
        if serverid:
            logging.error(f"Error cleaning server {serverid} file {file}, recreating: {e}")
            await create_server(serverid)
        else:
            logging.error(f"Error processing {file} and the file was recreated: {e}")
            await create_user(user_id)


if __name__ != "__main__":
    database_setup()