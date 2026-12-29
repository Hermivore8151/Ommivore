"""
Code exec in docker
No setup required
"""
from pathlib import Path
import subprocess
import asyncio
import logging
import shutil
import time
import os

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

def code_eval_setup():
    """
    Purpose: Setup for utils.code_eval (DO NOT RUN)
    Params:
        None
    Returns: Nothing
    """

    global root_path

    root_path = os.getcwd()

    LOGGING_LEVEL = logging.INFO
    logging.basicConfig(format="[%(asctime)s][%(levelname)s][%(funcName)s]: %(message)s", level=LOGGING_LEVEL)

############################################################################################################################################################################################################################################
# region SUBROUTINES
############################################################################################################################################################################################################################################

def run_code_get_path(code: str, pip_imports: str = ""):
    """
    Purpose: Creates the path for code to be executed in, while parsing saftey functions
    Params: 
        code: Code to create the file for
        pip_imports: What imports to include, parsed as import1, import2 ...
    Returns:
        The created file path
        The assigned ID
    """
    # Add saftey buffers, imports
    saftey_code = r"""import threading
import ctypes
import time
import os

def get_dir_size(path="."):
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(path):
        for f in filenames:
            try:
                fp = os.path.join(dirpath, f)
                total_size += os.path.getsize(fp)
            except FileNotFoundError:
                # File may have been deleted between walk and getsize
                continue
    return total_size

def file_watcher(max_size): # Max size a dir can be in bytes
    string_at = ctypes.string_at
    while True:
        size = get_dir_size()
        if size > max_size:
            ctypes.string_at = string_at
            ctypes.string_at(0)
        time.sleep(1)

threading.Thread(target=file_watcher, args=(1000000,), daemon=True).start()
"""

    if pip_imports:
        pip_list = pip_imports.replace(",", " ").split()
        pip_args = ", ".join(repr(pkg) for pkg in pip_list)  # safely wraps in quotes
        code = f"""{saftey_code}
import subprocess
subprocess.run(["pip", "install", {pip_args}])

print("IMPORTSPLIT")
{code}"""
    else:
        code = f"""{saftey_code}
print("IMPORTSPLIT")
{code}"""
    
    id_str = str(int(time.time() * 100000))
    logical_path = Path(root_path)
    path = logical_path / "evalcode" / id_str
    path.mkdir(parents=True, exist_ok=True)

    file_path = path / "user_code.py"
    file_path.write_text(code, encoding="utf-8")

    return file_path, id_str

# CPU is how much of % of a timeslice the docker instance as, eg 0.1 means 10ms out of 100ms
# Memory is how many megabytes of memory the program can have
# Network can be none for no network, and bridge for network
def run_code(file_path: Path, exec_time, cpu=0.1, memory=100, network="none"):
    """
    Purpose: Runs the provided code in a python docker container
    Params:
        file_path: The path to run the file from
        exec_time: When execution was started (for measuring)
        cpu: How much of the processor its given
        memory: How many MB of memory is given
        network: What network mode to use
    Returns: The code response
    """
    try:
        mount_path = str(file_path.parent).replace("\\", "/")

        logging.debug(f"Started a docker instance for code under {file_path} with ID {exec_time} | CPU: {cpu} | Memory: {memory} Mb | Network: {network}")

        cmd = [
            "docker", "run", "--rm",
            f"--cpus={cpu}",
            f"--memory={memory}m",
            f"--network={network}",
            "--read-only" if network != "bridge" else None,
            "--name", exec_time,
            "-v", f"{mount_path}:/usr/src/app:rw",
            "-w", "/usr/src/app",
            "python:3.11",
            "python3", file_path.name
        ]
        # Filter out any None values
        cmd = [arg for arg in cmd if arg is not None]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120, encoding="utf-8")

        logging.debug(f"Output: {result.stdout if result.returncode == 0 else result.stderr}")

        return result.stdout if result.returncode == 0 else result.stderr

    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", exec_time])
        logging.debug(f"Killed docker ID {exec_time}")
        return "Code execution timed out after 120 seconds."

    except Exception as e:
        return f"Error while running code: {e}"

    finally:
        if file_path.exists():
            logging.debug(f"Code execution of docker ID {exec_time} finished")
            shutil.rmtree(file_path.parent, ignore_errors=True)


def run_code_complete(code: str, cpu=0.01, memory=100, network="none", pip_imports=""):
    """
    Purpose: Wraps the code file creation and running into one subroutine
    Params:
        code: The code to run
        cpu: How much of the processor to assign
        memory: How many MB of memory is given
        network: The network mode to use
        pip_imports: The imports to add, formatted: import1, import2
    Returns: The response from running the code
    """
    path, exec_time = run_code_get_path(code, pip_imports)
    start_time = time.time()
    response = run_code(path, exec_time, cpu, memory, network)

    pos = response.find("IMPORTSPLIT")
    if pos > 0:
        response = response[pos+11:]
    response = response.replace("IMPORTSPLIT", "")

    time_taken = time.time() - start_time
    return response, time_taken

############################################################################################################################################################################################################################################
# region ASYNC WRAPPERS
############################################################################################################################################################################################################################################

async def async_run_code_complete(code: str, cpu=0.01, memory=100, network="none", pip_imports=""):
    """
    Purpose: Wraps the code file creation and running into one subroutine (ASYNC)
    Params:
        code: The code to run
        cpu: How much of the processor to assign
        memory: How many MB of memory is given
        network: The network mode to use
        pip_imports: The imports to add, formatted: import1, import2
    Returns: The response from running the code
    """
    return await asyncio.to_thread(run_code_complete, code, cpu, memory, network, pip_imports)
    
if __name__ != "__main__":
    code_eval_setup()