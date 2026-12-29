"""
tic tac toe command
run tic_tac_toe_setup() to setup
"""
import logging
import discord
import random
import uuid
import sys
import os

sys.path.append(os.getcwd())

from libs.database.database import command_counter, check_state, database
import libs.util.variables as helpers

############################################################################################################################################################################################################################################
# region COMMAND
############################################################################################################################################################################################################################################

async def tic_tac_toe_main(owner: discord.User, server: discord.Guild, opponent: discord.User):
    """
    Purpose: Initialises tictactoe
    Params:
        user: The user object who sent the message
        server: The discord server the message was sent in
        opponent: The user challenged for tictactoe
    Returns: Discord embed and view
    """
    cmd_id = int(uuid.uuid4().int)
    try:
        opponent_name = opponent.name
        opponent_id = opponent.id
    except:
        opponent_name = None
        opponent_id = None

    try:
        server_id = server.id
    except:
        server_id = None

    try:
        allowed, response = await check_state(owner.id, server_id, "tic_tac_toe")

        logging.info(f"{owner.name} [{owner.id}] Ran tic tac toe with the parameters: [opponent: {opponent_name} [{opponent_id}]], Allowed: {allowed}")

        await command_counter(owner.id, cmd_id, "tic_tac_toe", server_id=server_id, value=0)

        if not allowed:
            response = discord.Embed(title="Tic Tac Toe", description=response, colour=helpers.bot_colour)
            return response, None

        if opponent == owner and str(opponent.id) != "559811983512305693":
            response = discord.Embed(title="Tic Tac Toe", description="You can't challenge yourself!", colour=helpers.bot_colour)
            return response, None
        
        if not opponent:
            response = discord.Embed(title="Tic Tac Toe", description="Mention someone to challenge!", colour=helpers.bot_colour)
            return response, None

        
        view = discord.ui.View()

        accept = discord.ui.Button(label="Accept", style=discord.ButtonStyle.success)
        decline = discord.ui.Button(label="Decline", style=discord.ButtonStyle.danger)

        accept.callback = lambda interaction: accept_callback(interaction, owner, opponent, True)
        decline.callback = lambda interaction: accept_callback(interaction, owner, opponent, False)

        view.add_item(accept)
        view.add_item(decline)

        response = discord.Embed(title="Tic Tac Toe", description=f"{opponent.mention}, {owner.mention} Challenged you to a game of Tic Tac Toe, do you accept?", colour=helpers.bot_colour)
        response.set_footer(text=f"Owner: {owner.name} [{owner.id}] | Opponent: {opponent.name} [{opponent.id}]")

        return response, view
    finally:
        await command_counter(owner.id, cmd_id, "tic_tac_toe", False)

############################################################################################################################################################################################################################################
# region CALLBACKS
############################################################################################################################################################################################################################################

async def accept_callback(interaction: discord.Interaction, owner: discord.User, opponent: discord.User, action: bool):
    if interaction.user != opponent:
        await interaction.response.defer()
        response = discord.Embed(title="Tic Tac Toe", description=f"You aren't {opponent.mention}, you cant accept it for them!", colour=helpers.bot_colour)
        await interaction.followup.send(embed=response, ephemeral=True)
        return
    
    if action:
        players = [owner, opponent]
        x = random.choice(players)
        players.remove(x)
        o = players[0]

        buttons = construct_board(x, o)

        view = discord.ui.View()

        for button in buttons:
            view.add_item(button) # Construct a blank board, no editing needed

        state = mapping[""] * 9 # Set all positions to blank
        # Find the state by doing rfind on "."
        
        response = discord.Embed(title="Tic Tac Toe", description=f"{x.mention}, It is your go, you are `X`{state}.", colour=helpers.bot_colour)
        
        await interaction.response.edit_message(embed=response, view=view)

    else:
        response = discord.Embed(title="Tic Tac Toe", description=f"{opponent.mention} declined the game.", colour=helpers.bot_colour)
        view = discord.ui.View()

        declined = discord.ui.Button(label="Game Declined", disabled=True, style=discord.ButtonStyle.danger)

        view.add_item(declined)

        await interaction.response.edit_message(embed=response, view=view)

async def tic_tac_toe_callback(interaction: discord.Interaction, x: discord.User, o: discord.User, position: int):
    embed = interaction.message.embeds[0]
    desc = embed.description

    # Extract hidden board state from the embed
    start = desc.rfind("`") + 1
    end = desc.rfind(".")
    hidden_state = desc[start:end]

    # Map players
    players = {
        "X": x,
        "O": o,
    }

    # Decode the board
    board, next_player_char = decode_board(hidden_state)
    next_player = players[next_player_char]

    # Make sure it's the correct player's turn
    if interaction.user != next_player:
        error_embed = discord.Embed(title="Tic Tac Toe", description="It's not your turn!", colour=helpers.bot_colour)
        await interaction.response.send_message(embed=error_embed, ephemeral=True)
        return

    # Translate position into row/col
    row = (position - 1) // 3
    col = (position - 1) % 3

    # Prevent moves on already-filled cells, unlikely but may happen if the discord API misbehaves
    if board[row][col] != "":
        error_embed = discord.Embed(title="Tic Tac Toe", description="That cell is already taken!", colour=helpers.bot_colour)
        await interaction.response.send_message(embed=error_embed, ephemeral=True)
        return

    # Place the move
    board[row][col] = next_player_char

    # Check for win/draw
    result = check_for_win(board)  # 0 = ongoing, 1 = win, 2 = draw

    # Build updated buttons
    buttons = []
    pos_counter = 0
    for i in range(3):
        for j in range(3):
            pos_counter += 1
            cell_value = board[i][j]

            if cell_value == "":
                # Empty spot - clickable
                button = discord.ui.Button(label="-", style=discord.ButtonStyle.primary, row=i)
                button.callback = lambda inter, pos=pos_counter: tic_tac_toe_callback(inter, x, o, pos)
            else:
                # Filled spot - disabled with X or O
                style = discord.ButtonStyle.primary if cell_value == "X" else discord.ButtonStyle.danger
                button = discord.ui.Button(label=cell_value, style=style, row=i, disabled=True)

            buttons.append(button)

    view = discord.ui.View()

    for b in buttons:
        view.add_item(b)

    # Encode the board back into hidden state
    new_hidden_state = encode_board(board)

    # Prepare updated embed
    if result == 1:
        # Win
        winner = next_player
        dat = await database(winner.id, "READ", "ttt_win_count")
        dat += 1
        new_desc = f"{winner.mention} wins!\nOne win was awarded, you now have `{dat}` Wins\n`{new_hidden_state}."
        dat = await database(winner.id, "WRITE", "ttt_win_count", dat)
    elif result == 2:
        # Draw
        new_desc = f"It's a draw!\n`{new_hidden_state}."
    else:
        # Game still going - swap turn
        next_turn_char = "O" if next_player_char == "X" else "X"
        next_turn_user = players[next_turn_char]
        new_desc = f"{next_turn_user.mention}, it's your turn. You are `{next_turn_char}`{new_hidden_state}."

    new_embed = discord.Embed(title="Tic Tac Toe", description=new_desc, colour=helpers.bot_colour)
    player_x_name = players["X"].name
    player_x_id = players["X"].id
    player_o_name = players["O"].name
    player_o_id = players["O"].id
    new_embed.set_footer(text=f"X: {player_x_name} [{player_x_id}] | O: {player_o_name} [{player_o_id}]")

    # If game over, disable all buttons
    if result in (1, 2):
        final_view = discord.ui.View()
        for btn in buttons:
            btn.disabled = True
            final_view.add_item(btn)
        view = final_view

    # Update the original message
    await interaction.response.edit_message(embed=new_embed, view=view)


############################################################################################################################################################################################################################################
# region HELPERS
############################################################################################################################################################################################################################################

def check_for_win(grid: list):
    """
    Purpose: Checks for a win in the provided tictactoe board
    Params:
        grid: A list formatted [[row1], [row2], [row3]]
    Returns: An integer, 2 for a draw, 1 for a win, 0 for no win
    """
    # Check rows
    for row in grid:
        if row[0] != "" and row[0] == row[1] == row[2]:
            return 1

    # Check columns
    for col in range(3):
        if grid[0][col] != "" and grid[0][col] == grid[1][col] == grid[2][col]:
            return 1

    # Check diagonals
    if grid[0][0] != "" and grid[0][0] == grid[1][1] == grid[2][2]:
        return 1
    if grid[0][2] != "" and grid[0][2] == grid[1][1] == grid[2][0]:
        return 1

    # Draw (board full with no winner)
    if all(cell in ["X", "O"] for row in grid for cell in row):
        return 2

    # In-progress
    return 0

def construct_board(x: discord.User, o: discord.User):
    """
    Purpose: constructs the tictactoe board
    Params:
        x: The user assigned to X
        o: The user assigned to O
    Returns: a list of discord UI buttons formatted in a grid. (numbered 1-9 internally, each with a callback)
    """

    pos = 0

    buttons = []

    for i in range(3):
        for j in range(3):
            pos += 1
            button = discord.ui.Button(label="-", style=discord.ButtonStyle.primary, row=i)
            button.callback = lambda interaction, pos=pos: tic_tac_toe_callback(interaction, x, o, pos)
            buttons.append(button)

    return buttons

def decode_board(hidden_state: str):
    """
    Purpose: Turns hidden unicode characters into a 3x3 board array.
             \u200B = empty, \u200C = X, \u200D = O
    Params:
        hidden_state: The string of hidden characters
    returns:
        list: Mapping of the board,
        string: Next persons go
    """
    
    # Map characters to symbols
    flat_board = [mapping[ch] for ch in hidden_state]
    
    # Split into 3 rows
    board = [flat_board[i:i+3] for i in range(0, 9, 3)]
    
    # Count X and O
    x_count = flat_board.count("X")
    o_count = flat_board.count("O")
    
    # Determine whose turn
    if x_count == o_count:
        turn = "X"
    else:
        turn = "O"
    
    return board, turn

def encode_board(board: list[list[str]]) -> str:
    """
    Purpose: Encodes a 3x3 board back into the hidden unicode string.
    Params:
        board: List (the board layout, structured as [[row1], [row2], [row3]])
    Returns: The encoded string
    """

    return "".join(mapping[cell] for row in board for cell in row)

if __name__ != "__main__":
    mapping = {
        "\u200B": "",
        "\u200C": "X",
        "\u200D": "O",
        "": "\u200B",
        "X": "\u200C",
        "O": "\u200D"
    }