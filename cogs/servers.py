import discord
from discord.ext import commands

import os
import sys
sys.path.append(os.getcwd())

from libs.command.text.servers import servers_main
import libs.util.variables as helpers

class Servers(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Prefix
    @commands.command(aliases=["servers"])
    async def servers_prefix(self, ctx, user: discord.User=None, list_ids=0):
        bot_message = await ctx.reply(embed=discord.Embed(title="Servers", description="Performing Lookup", color=helpers.bot_colour))
        try:
            list_ids = int(list_ids)
        except:
            list_ids = 0

        embed, view = await servers_main(ctx.author, ctx.guild, user, list_ids)

        await bot_message.edit(embed=embed, view=view)


async def setup(bot: commands.Bot):
    await bot.add_cog(Servers(bot))