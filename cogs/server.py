import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.server import server_main
import libs.util.variables as helpers

class Server(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["server"])
    async def server_prefix(self, ctx, command: str = "", *, value: str = ""):
        r, view = await server_main(ctx.author, ctx.guild, command, value)

        t_val = value.split()
        if command.upper().strip() == "FAQ" and t_val[0] in ["OUTPUT", "OUT", "DISPLAY", "PRINT"]:
            for data in r:
                embed = discord.Embed(title="FAQ", description=r[0], color=helpers.bot_colour)
                embed.set_image(url=r[1])
                await ctx.send(embed=embed)
        await ctx.reply(embed=r, view=view)

    # Slash
    @app_commands.command(
        name="server", 
        description="Allows you to configure server settings for the bot, and ban people from using it"
    )
    @app_commands.allowed_contexts(guilds=True, dms=False, private_channels=False)
    @app_commands.describe(
        command="The command to be executed", 
        hide="[Optional] Should the command be hidden from others?"
    )
    @app_commands.choices(command=[
        app_commands.Choice(name="Ban", value="ban"),
        app_commands.Choice(name="Unban", value="unban"),
        app_commands.Choice(name="Disable command", value="disable"),
        app_commands.Choice(name="Enable command", value="enable"),
        app_commands.Choice(name="Logs", value="logs"),
        app_commands.Choice(name="Warns", value="warns"),
        app_commands.Choice(name="Channel", value="channel"),
        app_commands.Choice(name="Easteregg", value="easteregg")
    ])
    async def server_slash(self, interaction: discord.Interaction, command: str = "", value: str = "", hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        response, view = await server_main(interaction.user, interaction.guild, command, value)

        await interaction.followup.send(embed=response, view=view, ephemeral=hide)

async def setup(bot: commands.Bot):
    await bot.add_cog(Server(bot))