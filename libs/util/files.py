"""
File processing functions
"""
from pathlib import Path
import subprocess
import logging
import asyncio
import shutil
import time
import os

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

def files_setup():
    """
    Don't run me
    """
    global root_path

    root_path = Path(os.getcwd())
    
    LOGGING_LEVEL = logging.INFO
    logging.basicConfig(format="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s", level=LOGGING_LEVEL)

############################################################################################################################################################################################################################################
# region GENERAL
############################################################################################################################################################################################################################################

async def file_exists(path): # Async version of checking if a path exists
    """
    Purpose: Checks if a file exists (os wrapper)
    Params:
        path: Path to check exists
    Returns: Bool
        > True: Exists
        > False: Doesnt exist"""
    return await asyncio.to_thread(os.path.exists, path)

def file_watcher(max_size=1000000, interval=1.0):
    """
    Purpose: File Watcher for docker, prevents files from exceeding this size. Run in a seperate thread.
    Params:
        max_size: How big each directory can get
        interval: How often to scan the directory
    Returns: Nothing
    """
    root = root_path / "evalcode"
    
    while True:
        for subdir in root.iterdir():
            if not subdir.is_dir():
                continue

            total_size = 0
            for dirpath, _, filenames in os.walk(subdir):
                for f in filenames:
                    try:
                        fp = os.path.join(dirpath, f)
                        total_size += os.path.getsize(fp)
                    except FileNotFoundError:
                        continue

            if total_size > max_size:
                container_name = subdir.name  # assuming folder name == container name
                logging.warning(f"Killing container and deleting dir [{container_name}] due to size: {total_size} bytes")
                subprocess.run(["docker", "kill", container_name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                shutil.rmtree(f"{root}/{container_name}")
        time.sleep(interval)

if __name__ != "__main__":
    files_setup()