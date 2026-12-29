import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.admin import admin_main

class Admin(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix command
    @commands.command(aliases=["admin"])
    async def admin_prefix(self, ctx, command: str = "", user: str = None, value: str = ""):
        r = await admin_main(ctx.author, command=command, user=user, value=value)
        await ctx.reply(embed=r)

    # Slash command
    @app_commands.command(
        name="admin",
        description="[Internal Admin Only] THIS COMMAND IS AN INTERNAL COMMAND. YOU DO NOT NEED IT."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        command="[Optional] The command to be ran.",
        user="[Optional] What user to perform the command on.",
        value="[Optional] Parameter for whatever command is being ran.",
        hide="[Optional] Should the command be hidden from others?"
    )
    @app_commands.choices(command=[
        app_commands.Choice(name="Ban", value="ban"),
        app_commands.Choice(name="Unban", value="unban"),
        app_commands.Choice(name="Admin", value="admin"),
        app_commands.Choice(name="Scan", value="scan"),
        app_commands.Choice(name="Unadmin", value="unadmin"),
        app_commands.Choice(name="Sync", value="sync"),
        app_commands.Choice(name="Restart", value="restart"),
        app_commands.Choice(name="Reload", value="reload"),
        app_commands.Choice(name="Database Read", value="database"),
        app_commands.Choice(name="Database Write", value="database_w")
    ])
    async def admin_slash(self, interaction: discord.Interaction, command: str = "", user: discord.User = None, value: str = "", hide: bool = True):
        await interaction.response.defer(ephemeral=hide)
        r = await admin_main(interaction.user, command=command, user=user, value=value)
        await interaction.followup.send(embed=r)

async def setup(bot: commands.Bot):
    await bot.add_cog(Admin(bot))
