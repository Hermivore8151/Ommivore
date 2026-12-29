import os
import json
import asyncio
import logging

# Import your bot’s database core
from libs.database.database import _init_db, create_user, create_server, database, db # adjust import path if needed

USERDATA_DIR = "./userdata"
SERVERDATA_DIR = "./serverdata"

async def migrate():
    print("[MIGRATE] Starting JSON → SQLite migration…")
    await _init_db()

    # --- 1️⃣ Migrate global user data ---
    if os.path.isdir(USERDATA_DIR):
        user_files = [f for f in os.listdir(USERDATA_DIR) if f.endswith(".json")]
        print(f"[MIGRATE] Found {len(user_files)} global user files.")

        for i, filename in enumerate(user_files, 1):
            userid = filename.removesuffix(".json")
            path = os.path.join(USERDATA_DIR, filename)
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                
                # Ensure the user exists
                await create_user(userid)
                
                # Write full user data
                await database(userid, "WRITE", "all", data)
            except Exception as e:
                logging.error(f"Failed to migrate user {userid}: {e}")

            if i % 100 == 0:
                await db.commit()
        await db.commit()
        print("[MIGRATE] ✅ Global user migration complete.")

    # --- 2️⃣ Migrate server data ---
    if os.path.isdir(SERVERDATA_DIR):
        server_dirs = [
            d for d in os.listdir(SERVERDATA_DIR)
            if os.path.isdir(os.path.join(SERVERDATA_DIR, d))
        ]
        print(f"[MIGRATE] Found {len(server_dirs)} server folders.")

        for s_i, serverid in enumerate(server_dirs, 1):
            server_path = os.path.join(SERVERDATA_DIR, serverid)
            server_file = os.path.join(server_path, "server.json")

            # --- Server-level data ---
            if os.path.exists(server_file):
                try:
                    with open(server_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    await create_server(serverid)
                    await database("server", "WRITE", "all", data, serverid=serverid)
                except Exception as e:
                    logging.error(f"Failed to migrate server {serverid}: {e}")

            # --- Per-user server data ---
            for filename in os.listdir(server_path):
                if not filename.endswith(".json") or filename == "server.json":
                    continue
                userid = filename.removesuffix(".json")
                path = os.path.join(server_path, filename)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    await create_user(userid, serverid=serverid)
                    await database(userid, "WRITE", "all", data, serverid=serverid)
                except Exception as e:
                    logging.error(f"Failed to migrate {serverid}/{userid}: {e}")

            if s_i % 10 == 0:
                await db.commit()

        await db.commit()
        print("[MIGRATE] ✅ Server data migration complete.")

    print("[MIGRATE] 🎉 Migration finished successfully.")

if __name__ == "__main__":
    asyncio.run(migrate())
