"""
General Utilities
"""
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageStat
from wordfreq import top_n_list
from rapidfuzz import process
from mcrcon import MCRcon
from io import BytesIO
import collections
import threading
import colorsys
import requests
import logging
import discord
import asyncio
import aiohttp
import random
import math
import time
import ast
import sys
import os
import re

sys.path.append(os.getcwd())

import libs.util.variables as variables

############################################################################################################################################################################################################################################
# region SETUP
############################################################################################################################################################################################################################################

# Build the word set once (top 50k English words)
english_words = set(top_n_list("en", 50000))
# Optional: add common internet slang/acronyms
slang = {"lol", "brb", "idk", "u", "pls", "btw", "lmao", "wtf"}
word_set = english_words | slang

############################################################################################################################################################################################################################################
# region GENERAL
############################################################################################################################################################################################################################################

def clamp(val, min_val, max_val):
    """
    A clamp. WHY DO YOU NEED TO KNOW WHAT A CLAMP DOES?
    """
    return max(min_val, min(max_val, val))

def colour_average(img: Image.Image) -> tuple[int, int, int]:
    """
    Purpose: Returns the average colour of an image
    Params:
        img: A pillow image
    Returns: tuple of the RGB Average
    """
    stat = ImageStat.Stat(img.convert("RGB"))
    r, g, b = stat.mean  # returns floats
    return (int(r), int(g), int(b))

def image_to_bytesio(image: Image.Image, fmt: str = "PNG") -> BytesIO:
    """
    Purpose: Converts an PIL Image into BytesIO
    Params:
        image: Image to convert
    Returns: BytesIO buffer of the iamge
    """
    if not isinstance(fmt, str):
        fmt = str(fmt or "PNG")  # fallback to PNG if None
    buffer = BytesIO()
    image.save(buffer, format=fmt.upper())
    buffer.seek(0)
    return buffer

# fetches pfp of a user and returns a pillow image file
async def get_pfp(user: discord.User):
    """
    Purpose: Fetches the profile picture of a discord user
    Params:
        User: The user object of the target discord user
    Returns: PIL Image
    """
    async with aiohttp.ClientSession() as session:
        async with session.get(user.avatar.url) as resp:
            if resp.status == 200:
                img_bytes = await resp.read()
                return Image.open(BytesIO(img_bytes)).convert("RGBA")

# Function to perform a get request
def get_request(link, params=None, headers=None) -> requests.Response:
    """
    Purpose: Wrapper of requests.get
    Params:
        link: The target URL
        params: URL params
        headers: URL headers
    Returns: Response
    """
    response = requests.get(link, params=params, headers=headers)

    logging.debug(f"A http get request was made to {link} {params} with the headers {headers}, it returned code {response}")
        
    if str(response.status_code) != "200":
        return response.status_code
    else:
        return response
    
# Checks if an image is an image, or a URL to download
def load_image(img_or_url) -> Image.Image:
    """
    Purpose: Checks if the provided var is a PIL image or a url, if its a URL it fetches the image
    Params:
        img_or_url: Image or URL to check
    Returns:
        PIL (RGBA) Image
    """
    if isinstance(img_or_url, Image.Image):
        return img_or_url.convert("RGBA")
    elif isinstance(img_or_url, str) and img_or_url.startswith("http"):
        response = requests.get(img_or_url)
        img = Image.open(BytesIO(response.content))
        return img.convert("RGBA")
    raise ValueError("Input must be a PIL.Image or image URL string")
    
def mc_command(command: str, server: str = "2") -> str:
    """
    Purpose: Executes the command on the target minecraft server
    Params:
        command: The command to run
        server: the target server(1 for vanilla, 2 for modded)
    Returns: The command response
    """

    headers = {
        "Authorization": variables.webserver_tokens["rcon"]
    }

    json = {
        "command": command,
        "server": server
    }
    response = requests.post(f"http://{variables.local_webserver_ip}:{variables.local_webserver_port}/api/minecraft/rcon", json=json, headers=headers).json()
    response = response["output"]

    logging.debug(f"A minecraft command was ran. command: {command} Response: {response}")

    return response
    
def os_cmd(cmd: str):
    """
    Purpose: os.system() wrapper
    Params:
        cmd: Command to run
    Returns: Nothing
    """
    os.system(cmd)

def rgb_to_hsv_normalised(rgb: list) -> tuple:
    """
    Purpose: Simple helper for rgb_to_hsv from colour sys
    Params:
        rgb: List of RGB, formatted [r, g, b]
    Returns: Tuple of the corresponding HSV
    """
    h, s, v = colorsys.rgb_to_hsv(rgb[0]/255, rgb[1]/255, rgb[2]/255)
    h, s, v = round(h * 360, 2), round(s * 100, 2), round(v * 100, 2)
    return h, s, v
    
# Converts a string into a list
def safe_eval_list(input_str: str) -> list:
    """
    Purpose: 
        Converts a string into a list
    Params:
        input_str: The string to input
    Returns: 
        The evaluated list
    """
    try:
        result = ast.literal_eval(input_str)
        if isinstance(result, list):  # make sure its a list
            return result
        else:
            return None
    except:
        return None

def is_real_word(
    word: str, 
    word_set: set = word_set, 
    score_cutoff: int = 85
    ) -> bool:
    """
    Purpose:
        Check if a word is real using exact match or fuzzy matching.
    Params:
        word: The word to check
        word_set: Word set to use
        score_cutoff: The score it has to achieve"""
    word_lower = word.lower()
    if word_lower in word_set:
        return True
    # Fuzzy check using RapidFuzz
    match, score, _ = process.extractOne(word_lower, word_set, score_cutoff=score_cutoff)
    return match is not None

def sanitise_repetition(
    text: str,
    max_repeat: int = 2,
    threshold: float = 0.4,
    window_size: int = 8,
    max_invalid: int = 5
    ) -> str:
    """
    Purpose:
        tries to compress down repetition and spam in sentences with rhythm detection, word validation etc
    Params:
        text: Text to sanitise
        max_repeat: Amount of times a word or character can be repeated/will be repeated to
        threshold: % That a window_size can contain the same character, eg 0.4 means 40% of characters can be the same in one chunk
        window_size: the size of each "chunk"
        max_invalid: Maximum amount of invalid chunks that can be together before being removed
    Returns:
        A sanitised string
    """

    # --- Quick collapse of obvious repeats like "aaaaaa" -> "aa"
    text = re.sub(r'(.+?)\1+', lambda m: m.group(1) * max_repeat, text)

    # --- Split into manageable chunks
    def split_list(seq, n):
        avg = len(seq) / float(n)
        out, last = [], 0.0
        while last < len(seq):
            out.append(seq[int(last):int(last + avg)])
            last += avg
        return ["".join(x) for x in out]

    chunks = split_list(list(text), math.ceil(len(text) / window_size))
    new_chunks = chunks.copy()

    valid_punctuation = {",", ":", ";"}
    charset = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890")

    # --- Helper: detect repeating sequence inside diffs
    def find_repeating_pattern(seq):
        n = len(seq)
        for size in range(1, n // 2 + 1):
            if n % size == 0:  # must divide evenly
                pattern = seq[:size]
                if pattern * (n // size) == seq:
                    return pattern
        return None

    # --- Helper: detect "rhythmic" spam like ababab or spaced symbols
    def detect_spacing_pattern(chunk, max_repeat):
        positions = {}
        for i, ch in enumerate(chunk):
            positions.setdefault(ch, []).append(i)

        for ch, pos_list in positions.items():
            if len(pos_list) < 4:
                continue
            diffs = [b - a for a, b in zip(pos_list, pos_list[1:])]
            # constant rhythm (aaaa every 2 chars) OR repeating diff pattern
            if len(set(diffs)) == 1 or find_repeating_pattern(diffs):
                return re.sub(f"{re.escape(ch)}+", ch * max_repeat, chunk), True
        return chunk, False

    # --- Main processor for each chunk
    def process_chunk(chunk: str):
        # 1. Threshold check (too much of one bad char = spam)
        freq = collections.Counter(chunk)
        for char, count in freq.items():
            if char not in charset and count / len(chunk) >= threshold:
                return "", False  # nuke this chunk

        # 2. Word check
        words = chunk.split()
        cleaned_words = [re.sub(r"[,:;]", "", w) for w in words]
        if any(is_real_word(w) for w in cleaned_words):
            return chunk, True


        # 3. Rhythm check
        chunk, flagged = detect_spacing_pattern(chunk, max_repeat)
        if flagged:
            return chunk, False

        return chunk, False

    # --- Process all chunks
    for i, chunk in enumerate(chunks):
        chunk, is_word = process_chunk(chunk)
        new_chunks[i] = (chunk, is_word)

    # --- Remove too many "invalid" chunks in a row
    cleaned_chunks = []
    count = 0
    for chunk, is_word in new_chunks:
        if is_word:
            count = 0
            cleaned_chunks.append(chunk)
        else:
            count += 1
            if count <= max_invalid:
                cleaned_chunks.append(chunk)
            else:
                cleaned_chunks.append("")

    return "".join(cleaned_chunks)

def split_list(alist: list, wanted_parts: int = 2) -> list:
    """
    Purpose: Splits a list into so many parts
    Params:
        alist: The list to split
        wanted_parts: [OPTIONAL] How many parts to split the list into
    Returns:
        The list split into desired segments
    """
    length = len(alist)
    return [alist[i*length // wanted_parts: (i+1)*length // wanted_parts] for i in range(wanted_parts)] # This logic hurts my brain
    
def unix_to_time_elapsed(time:int) -> str:
    """
    Purpose: Converts x seconds into however many days, hours, minutes and seconds
    Params:
        time: The time to convert
    Returns: 
        Time in days, hours, minutes and seconds (string)
    """
    # Calculate days, hours, minutes, and seconds
    days = int(time // (24 * 3600))
    hours = int((time % (24 * 3600)) // 3600)
    minutes = int((time % 3600) // 60)
    seconds = int(time % 60)

    # Prepare the display string based on the components
    time_parts = []
    if days > 0:
        time_parts.append(f"{days} days")
    if hours > 0:
        time_parts.append(f"{hours} hours")
    if minutes > 0:
        time_parts.append(f"{minutes} minutes")
    if seconds > 0 or not time_parts:  # Include seconds if it's the smallest unit or no larger units are present
        time_parts.append(f"{seconds} seconds")

    time_displayed = ', '.join(time_parts)

    return time_displayed

def parse_colour_input(colour_input: str = None) -> tuple:
    """
    Purpose: Turns a colour input (HEX, RGB or HSV) into rgb
    Params:
        colour_input: The string to parse
            > HEX (1–6 digits, expands appropriately)
            > rgb(R, G, B)
            > hsv(H, S, V) — where H is 0–360, S/V are 0–100 (can be floats)
    Returns:
        ((R, G, B), True) if successful, else (random RGB, False)
    """
    if not colour_input or not colour_input.strip():
        return tuple(random.randint(0, 255) for _ in range(3)), False

    colour_input = colour_input.strip().lower()

    # HEX
    hex_match = re.fullmatch(r"#?([0-9a-f]{1,6})", colour_input)
    if hex_match:
        hex_val = hex_match.group(1)
        n = len(hex_val)

        if n == 1:
            hex_val *= 6
        elif n == 2:
            hex_val *= 3
        elif n == 3:
            hex_val = ''.join([ch * 2 for ch in hex_val])
        elif n == 4 or n == 5:
            hex_val = ''.join([hex_val[0]*2, hex_val[1]*2, hex_val[2]*2])
        elif n == 6:
            pass

        r = int(hex_val[0:2], 16)
        g = int(hex_val[2:4], 16)
        b = int(hex_val[4:6], 16)
        return (r, g, b), True

    # RGB
    rgb_match = re.match(r"rgb\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)", colour_input)
    if rgb_match:
        r, g, b = map(float, rgb_match.groups())
        r = int(clamp(r, 0, 255))
        g = int(clamp(g, 0, 255))
        b = int(clamp(b, 0, 255))
        return (r, g, b), True

    # HSV
    hsv_match = re.match(r"hsv\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*\)", colour_input)
    if hsv_match:
        try:
            h, s, v = map(float, hsv_match.groups())
            h = clamp(h, 0, 360) / 360.0
            s = clamp(s, 0, 100) / 100.0
            v = clamp(v, 0, 100) / 100.0
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            return (int(r * 255), int(g * 255), int(b * 255)), True
        except ValueError:
            pass  # Fall through to random

    # Fallback: random color
    return tuple(random.randint(0, 255) for _ in range(3)), False

def wordlike_to_time(wordlike: str):
    """
    Purpose: 
        Converts a wordlike time (eg 3w, 3d, 3m, 3mo) to the seconds correlated
    Params:
        worldlike: The words to convert to a time
    Returns: 
        Bool stating if it was successful
        Integer for the time correlated, or -1 if it couldnt match
    """
    wordlike = str(wordlike)  # ensure string

    timestamp = {
        "s": 1,
        "m": 60,
        "h": 3600,
        "d": 86400,
        "w": 604800,
        "mo": 2678400,
        "y": 31536000
    }

    matches = re.findall(r"(\d+)([a-zA-Z]+)", wordlike)

    # Case 1: number only, no unit → treat as seconds
    if not matches and wordlike.isdigit():
        return True, int(wordlike)

    # Case 2: parse number+unit pairs
    if not matches:
        return False, -1

    total_seconds = 0
    for num, unit in matches:
        unit = unit.lower()
        if unit not in timestamp:
            return False, -1
        total_seconds += int(num) * timestamp[unit]

    return True, total_seconds

############################################################################################################################################################################################################################################
# region ASYNC WRAPPERS
############################################################################################################################################################################################################################################

async def async_colour_average(img: Image.Image) -> tuple[int, int, int]:
    """
    Purpose: Returns the average colour of an image
    Params:
        img: A pillow image
    Returns: tuple of the RGB Average
    """
    return await asyncio.to_thread(colour_average, img)

async def async_image_to_bytesio(image: Image.Image) -> BytesIO:
    """
    Purpose: Converts an PIL Image into BytesIO (ASYNC)
    Params:
        image: Image to convert
    Returns: BytesIO buffer of the iamge
    """
    return await asyncio.to_thread(image_to_bytesio, image)
    
async def async_load_image(img_or_url) -> Image.Image:
    """
    Purpose: Checks if the provided var is a PIL image or a url, if its a URL it fetches the image (ASYNC)
    Params:
        img_or_url: Image or URL to check
    Returns:
        PIL (RGBA) Image
        """
    return await asyncio.to_thread(load_image, img_or_url)


# Async wrapper to run the request get in async
async def async_get_request(link: str, params: dict = None, headers: dict = None) -> requests.Response:
    """
    Purpose: Async wrapper of requests.get
    Params:
        link: The target URL
        params: URL params
        headers: URL headers
    Returns: Response
    """
    return await asyncio.to_thread(get_request, link, params, headers)
    
async def async_mc_command(command: str) -> str:
    """
    Purpose: Executes the command on the target minecraft server (ASYNC)
    Params:
        command: The command to run
    Returns: The command response
    """
    return await asyncio.to_thread(mc_command, command)
    
async def async_os_cmd(cmd):
    """
    Purpose: os.system() wrapper (ASYNC)
    Params:
        cmd: Command to run
    Returns: Nothing
    """
    loop = asyncio.get_event_loop()

    with ThreadPoolExecutor() as executor:
        return await loop.run_in_executor(executor, os_cmd, cmd)