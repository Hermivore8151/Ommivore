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
import aiosqlite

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

    global db
    global db_initialized
    global init_lock
    global db_locks

    root_path = os.getcwd()
    file_locks = defaultdict(asyncio.Lock)

    base_data = {
        "admin": 0,
        "ratelimit_bypass": False,
        "scan_permission": False,
        "bans": [],
        "ttt_win_count": 0,
        "rps_win_count": 0,
        "command_history": [],
        "ai_context": [],
        "ai_model": "gemini",
        "responsive_ai": False,
        "exploit_server_history": []
    }

    base_server_data = {
        "channel": 0,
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

    # New database initialization
    db = None
    db_initialized = False
    init_lock = asyncio.Lock()

    db_locks = {
        "servers": asyncio.Lock(),
        "server_users": asyncio.Lock(),
        "global_users": asyncio.Lock()
    }

    LOGGING_LEVEL = logging.INFO
    logging.basicConfig(format="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s", level=LOGGING_LEVEL)

############################################################################################################################################################################################################################################
# region DATABASE INITIALIZATION
############################################################################################################################################################################################################################################

async def _init_db():
    """Initialize SQLite database with required tables"""
    global db, db_initialized
    
    if db_initialized:
        return
    
    async with init_lock:
        if db_initialized:
            return
            
        try:
            db = await aiosqlite.connect('bot_database.db')
            
            # Create tables with single JSON column - using data_json instead of data (to avoid SQL keyword)
            await db.execute('''CREATE TABLE IF NOT EXISTS global_users (
                userid TEXT PRIMARY KEY,
                data_json TEXT NOT NULL
            )
            ''')

            await db.execute('''CREATE TABLE IF NOT EXISTS server_users (
                serverid TEXT NOT NULL,
                userid TEXT NOT NULL,
                data_json TEXT NOT NULL,
                PRIMARY KEY (serverid, userid)
            )
            ''')

            await db.execute('''CREATE TABLE IF NOT EXISTS servers (
                serverid TEXT PRIMARY KEY,
                data_json TEXT NOT NULL
            )
            ''')
            
            await db.commit()
            db_initialized = True
            logging.info("Database initialized successfully")
        except Exception as e:
            logging.error(f"Database initialization failed: {e}")
            # Don't set db_initialized to True on failure
            if db:
                await db.close()
                db = None
            raise  # Re-raise the exception so it's properly handled

############################################################################################################################################################################################################################################
# region FILE CREATION
############################################################################################################################################################################################################################################

async def create_user(userid, admin=0, serverid=None):
    """
    Purpose: To create the user database entries
    Params:
        userid: The ID of the user to create
        admin: The permission level they should be given
        serverid: The ID of the server to create, None for global database
    Returns: Nothing
    """
    userid = str(userid)
    logging.debug(f"New user created: {userid}, Admin: {admin}, Server: {serverid}")
    
    # Ensure database is initialized
    await _init_db()
    
    # Prepare data
    data = base_data.copy()
    data["admin"] = admin
    data_json = json.dumps(data, indent=4)
    
    if serverid:
        serverid = str(serverid)
        await db.execute(
            "INSERT OR REPLACE INTO server_users (serverid, userid, data_json) VALUES (?, ?, ?)",
            (serverid, userid, data_json)
        )
    else:
        await db.execute(
            "INSERT OR REPLACE INTO global_users (userid, data_json) VALUES (?, ?)",
            (userid, data_json)
        )
    
    await db.commit()

async def create_server(serverid):
    """
    Purpose: To create the server database entry
    Params:
        serverid: The ID of the server to create
    Returns: Nothing
    """
    serverid = str(serverid)
    logging.debug(f"New server created: {serverid}")
    
    # Ensure database is initialized
    await _init_db()
    
    data_json = json.dumps(base_server_data, indent=4)
    await db.execute(
        "INSERT OR REPLACE INTO servers (serverid, data_json) VALUES (?, ?)",
        (serverid, data_json)
    )
    await db.commit()

async def add_val(keyname, keyvalue, server=False):
    """
    Purpose: Adds the specified value to all user/server databases
    Params:
        keyname: The key of the value to add
        keyvalue: The value of the added key
        server: If it should add to servers instead of users
    Returns: Nothing
    """
    start_op = time.time()
    
    # Ensure database is initialized
    await _init_db()
    
    if server:
        # Update all server entries
        cursor = await db.execute("SELECT serverid, data_json FROM servers")
        rows = await cursor.fetchall()
        
        for serverid, data_json in rows:
            try:
                data = json.loads(data_json)
                data[keyname] = keyvalue
                new_data = json.dumps(data, indent=4)
                await db.execute(
                    "UPDATE servers SET data_json = ? WHERE serverid = ?",
                    (new_data, serverid)
                )
            except Exception as e:
                logging.error(f"Error updating server {serverid}: {e}")
        
        await db.commit()
        logging.info(f"Added {keyname}:{keyvalue} to servers in {round(time.time() - start_op, 2)}s")
    else:
        # Update all global user entries
        cursor = await db.execute("SELECT userid, data_json FROM global_users")
        rows = await cursor.fetchall()
        
        for userid, data_json in rows:
            try:
                data = json.loads(data_json)
                data[keyname] = keyvalue
                new_data = json.dumps(data, indent=4)
                await db.execute(
                    "UPDATE global_users SET data_json = ? WHERE userid = ?",
                    (new_data, userid)
                )
            except Exception as e:
                logging.error(f"Error updating user {userid}: {e}")
        
        await db.commit()
        logging.info(f"Added {keyname}:{keyvalue} to users in {round(time.time() - start_op, 2)}s")

############################################################################################################################################################################################################################################
# region CORE SYSTEM
############################################################################################################################################################################################################################################

async def database(userid, action="read", item=None, value=None, serverid=None):
    """
    Purpose: Function to actually read/write to the database
    Params:
        userid: The userID to target
        action: Wether it should read or write
        item: The key of the item to read from
        value: Used during writing, the value that the item should be set to
        serverid: If its writing to a global (None) or to a server (provide ID)
    returns:
        During read: It returns the requested information
    """
    # Ensure database is initialized
    try:
        await _init_db()
    except Exception as e:
        logging.error(f"Database initialization failed: {e}")
        return None
    
    if item:
        item = item.lower()
    userid = str(userid)
    
    # Determine table and conditions
    if serverid is None:
        table = "global_users"
        condition = (userid,)
        data_column = "data_json"
    elif userid == "server":
        table = "servers"
        condition = (serverid,)
        data_column = "data_json"
    else:
        table = "server_users"
        condition = (serverid, userid)
        data_column = "data_json"
    
    logging.debug(f"DB access: {table}, {condition}, action={action}, item={item}, value={value}")

    lock = db_locks[
        "server_users" if table == "server_users"
        else "servers" if table == "servers"
        else "global_users"
    ]
    
    # Read operation
    if action.upper() == "READ":
        try:
            async with db_locks[
                "server_users" if table == "server_users"
                else "servers" if table == "servers"
                else "global_users"
            ]:
                cursor = await db.execute(
                    f"SELECT {data_column} FROM {table} WHERE {'serverid = ? AND userid = ?' if table == 'server_users' else 'userid = ?' if table == 'global_users' else 'serverid = ?'}",
                    condition
                )
                row = await cursor.fetchone()
            
            # Create default entry if not exists
            if not row:
                if table == "servers":
                    await create_server(serverid)
                elif table == "server_users":
                    await create_user(userid, serverid=serverid)
                else:
                    await create_user(userid)
                
                # Retry the read
                async with db_locks[
                    "server_users" if table == "server_users"
                    else "servers" if table == "servers"
                    else "global_users"
                ]:
                    cursor = await db.execute(
                        f"SELECT {data_column} FROM {table} WHERE {'serverid = ? AND userid = ?' if table == 'server_users' else 'userid = ?' if table == 'global_users' else 'serverid = ?'}",
                        condition
                    )
                    row = await cursor.fetchone()
            
            if not row:
                return None
                
            try:
                data = json.loads(row[0])
            except (TypeError, json.JSONDecodeError) as e:
                logging.error(f"Error decoding JSON from {table} for {condition}: {e}")
                return None
            
            if item == "all":
                return data
            return data.get(item)
        except Exception as e:
            logging.error(f"Database read error: {e}")
            return None
    
    # Write operation
    elif action.upper() == "WRITE":
        try:
            # Get current data
            async with db_locks[
                "server_users" if table == "server_users"
                else "servers" if table == "servers"
                else "global_users"
            ]:
                cursor = await db.execute(
                    f"SELECT {data_column} FROM {table} WHERE {'serverid = ? AND userid = ?' if table == 'server_users' else 'userid = ?' if table == 'global_users' else 'serverid = ?'}",
                    condition
                )
                row = await cursor.fetchone()
            
            # Create default entry if not exists
            if not row:
                if table == "servers":
                    await create_server(serverid)
                elif table == "server_users":
                    await create_user(userid, serverid=serverid)
                else:
                    await create_user(userid)
                
                # Retry the read
                async with db_locks[
                    "server_users" if table == "server_users"
                    else "servers" if table == "servers"
                    else "global_users"
                ]:
                    cursor = await db.execute(
                        f"SELECT {data_column} FROM {table} WHERE {'serverid = ? AND userid = ?' if table == 'server_users' else 'userid = ?' if table == 'global_users' else 'serverid = ?'}",
                        condition
                    )
                    row = await cursor.fetchone()
            
            if not row:
                return None
                
            try:
                data = json.loads(row[0])
            except (TypeError, json.JSONDecodeError) as e:
                logging.error(f"Error decoding JSON from {table} for {condition}: {e}")
                data = {}
            
            # Update the specific item
            if item == "all":
                data = value
            else:
                data[item] = value
            
            # Save back to database
            async with db_locks[
                "server_users" if table == "server_users"
                else "servers" if table == "servers"
                else "global_users"
            ]:
                await db.execute(
                    f"UPDATE {table} SET {data_column} = ? WHERE {'serverid = ? AND userid = ?' if table == 'server_users' else 'userid = ?' if table == 'global_users' else 'serverid = ?'}",
                    (json.dumps(data, indent=4), *condition)
                )
                await db.commit()
            return True
        except Exception as e:
            logging.error(f"Database write error: {e}")
            return None

############################################################################################################################################################################################################################################
# region VALIDATION
############################################################################################################################################################################################################################################

async def check_state(userid, serverid, command):
    """
    Purpose: To check if the user is authorized to run a command
    Params:
        userid: The user to target
        serverid: The server to target
        command: The command to check
    Returns: Bool
        > True: Allowed
        > False: Disallowed
    """
    # This function uses database() which now uses SQL
    # No changes needed as it uses the same interface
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
    if str(userid) == "559811983512305693": # Override
        return True, "Allowed"
    
    if user_data["admin"] < 0:
        return False, "NEGATIVE ADMIN?? HOW??"

    if user_data["admin"]:
        return True, "Allowed"

    bans = user_data["bans"]
    
    if "all" in bans:
        return False, "You are banned from all commands, how have you done that..."
    
    if command in bans:
        return False, f"You are banned from {command}."
    
    if serverid:
        # Server handling
        disabled = server_data["disabled"]

        if "all" in disabled:
            return False, "An administrator disabled all commands... not sure why..."
        
        if command in disabled:
            return False, f"{command} is disabled"
        
        # Server (User) handling
        bans = server_user_data["bans"]

        if "all" in bans:
            return False, "You are banned from all commands, how have you done that..."

        if command in bans:
            return False, f"You are banned from {command}."
    
    # Final handling for less important things
    if user_data["ratelimit_bypass"]:
        return True, "Allowed"
    
    points = 0
    # Count active command value
    for command in user_data["command_history"][:100]:
        if command["state"]["active"]:
            points += command["state"]["value"]

    if points > 1:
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

async def list_users(
    server: bool = False,
    server_users: bool = False,
    server_id: str | None = None,
    ) -> list[str]:
    """
    Purpose:
    Lists user or server IDs from the SQLite database.

    Params:
        server: If True, lists all servers from the servers table.
        server_users: If True, lists all users belonging to a specific server. (Server ID needed)
        server_id: The server ID to list users from (used with server_users=True).

    Returns:
        A list of IDs (users or servers depending on parameters).
    """

    if db is None:
        raise RuntimeError("Database not initialized")

    # List all global users
    if not server and not server_users:
        async with db.execute("SELECT userid FROM global_users") as cursor:
            return [row[0] async for row in cursor]

    # List all servers
    if server and not server_users:
        async with db.execute("SELECT serverid FROM servers") as cursor:
            return [row[0] async for row in cursor]

    # List users from a specific server
    if server_users and server_id:
        async with db.execute(
            "SELECT userid FROM server_users WHERE serverid = ?",
            (server_id,),
        ) as cursor:
            return [row[0] async for row in cursor]

    # Invalid usage
    raise ValueError("Invalid parameters for list_users()")

async def clean_file(file: str, serverid: str | None = None):
    """
    Purpose:
        Correct database entries that may be corrupted, written incorrectly, or outdated.
    Params:
        file: The filename (for user entries, e.g., '123456789.json').
        serverid: If provided, targets server entries.
            > If serverid is provided and file == "server.json", it will clean that server record.
    Returns:
        None
    """
    return
    try:
        if serverid:
            # --- SERVER-SCOPE CLEAN ---
            if file == "server.json":
                # Load or create server
                dat = await database("server", "READ", "all", serverid=serverid)
                if not dat:
                    await create_server(serverid)
                    dat = await database("server", "READ", "all", serverid=serverid)

                # Expected key type definitions
                numbers = []
                bools = ["eastereggs"]
                arrays = ["disabled", "bans", "mutes", "kicks", "warns", "purges", "faq_pages"]
                strings = []

                types = [
                    [numbers, (int, float), 0],
                    [bools, bool, False],
                    [arrays, list, []],
                    [strings, str, ""],
                ]

                todo = []
                for keys, expected_type, default in types:
                    for key in keys:
                        if not isinstance(dat.get(key), expected_type):
                            logging.warning(f"Server {serverid} has invalid '{key}', correcting.")
                            todo.append(database("server", "WRITE", key, default, serverid=serverid))

                await asyncio.gather(*todo)

                # If identical to base, do minimal reset
                if dat == base_server_data:
                    await database("server", "WRITE", "bans", [], serverid=serverid)

            else:
                # --- SERVER USER CLEAN ---
                user_id = file.split(".")[0]
                dat = await database(user_id, "READ", "all", serverid=serverid)
                if not dat:
                    await create_user(user_id, serverid=serverid)
                    dat = await database(user_id, "READ", "all", serverid=serverid)

                numbers = ["admin", "ttt_win_count", "rps_win_count"]
                bools = ["ratelimit_bypass", "responsive_ai", "scan_permission"]
                arrays = ["bans", "ai_context", "exploit_server_history", "command_history"]
                strings = ["ai_model"]

                types = [
                    [numbers, (int, float), 0],
                    [bools, bool, False],
                    [arrays, list, []],
                    [strings, str, ""],
                ]

                todo = []
                for keys, expected_type, default in types:
                    for key in keys:
                        if not isinstance(dat.get(key), expected_type):
                            logging.warning(f"{file} (srv {serverid}) has invalid '{key}', correcting.")
                            todo.append(database(user_id, "WRITE", key, default, serverid=serverid))

                await asyncio.gather(*todo)

                # Reset irrelevant values
                await database(user_id, "WRITE", "ratelimit_bypass", False, serverid=serverid)

                # Clean command history
                cmd_history_rewrite = []
                for cmd in dat.get("command_history", []):
                    if cmd["time"] + 60 < time.time():
                        cmd["state"]["active"] = False
                    cmd_history_rewrite.append(cmd)
                await database(user_id, "WRITE", "command_history", cmd_history_rewrite, serverid=serverid)

                # Delete row if completely default
                dat = await database(user_id, "READ", "all", serverid=serverid)
                if dat == base_data:
                    await db.execute(
                        "DELETE FROM server_users WHERE serverid = ? AND userid = ?",
                        (serverid, user_id),
                    )
                    await db.commit()

        else:
            # --- GLOBAL USER CLEAN ---
            user_id = file.split(".")[0]
            dat = await database(user_id, "READ", "all")
            if not dat:
                await create_user(user_id)
                dat = await database(user_id, "READ", "all")

            numbers = ["admin", "ttt_win_count", "rps_win_count"]
            bools = ["ratelimit_bypass", "responsive_ai", "scan_permission"]
            arrays = ["bans", "ai_context", "exploit_server_history", "command_history"]
            strings = ["ai_model"]

            types = [
                [numbers, (int, float), 0],
                [bools, bool, False],
                [arrays, list, []],
                [strings, str, ""],
            ]

            todo = []
            for keys, expected_type, default in types:
                for key in keys:
                    if not isinstance(dat.get(key), expected_type):
                        logging.warning(f"{file} has invalid '{key}', correcting.")
                        todo.append(database(user_id, "WRITE", key, default))
            await asyncio.gather(*todo)

            # Reset irrelevant values
            await database(user_id, "WRITE", "ratelimit_bypass", False)

            # Clean command history
            cmd_history_rewrite = []
            for cmd in dat.get("command_history", []):
                if cmd["time"] + 60 < time.time():
                    cmd["state"]["active"] = False
                cmd_history_rewrite.append(cmd)
            await database(user_id, "WRITE", "command_history", cmd_history_rewrite)

            
            if not dat.get("command_history"):
                await db.execute("DELETE FROM global_users WHERE userid = ?", (user_id,))
                await db.commit()
                logging.info(f"Purged user {user_id}")

    except Exception as e:
        if serverid:
            logging.error(f"Error cleaning server {serverid} file {file}, recreating: {e}")
            await create_server(serverid)
        else:
            logging.error(f"Error cleaning {file}, recreating: {e}")
            await create_user(file.split(".")[0])


if __name__ != "__main__":
    database_setup()