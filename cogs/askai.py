import discord
from discord.ext import commands
from discord import app_commands

import os
import sys
sys.path.append(os.getcwd())

from libs.database.database import database
from libs.util.ai import async_model_exists
import libs.util.variables as helpers

from libs.command.text.askai import askai_main

class AskAI(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        self._askai_summarise = app_commands.ContextMenu(
            name="Summarise",
            callback=self.askai_summarise
        )

        self._askai_translate = app_commands.ContextMenu(
            name="Translate [Enlish]",
            callback=self.askai_translate
        )

        self.bot.tree.add_command(self._askai_summarise)
        self.bot.tree.add_command(self._askai_translate)

    # Prefix
    @commands.command(aliases=["askai", "ai"])
    async def askai_prefix(self, ctx, *, content: str = ""):
        if ctx.message.attachments:
            image_link = ctx.message.attachments
        else:
            image_link = None

        # Check for reply context
        reply_chain = []

        if ctx.message.reference:  # if the message is a reply
            try:
                replied_to = await ctx.channel.fetch_message(ctx.message.reference.message_id)
                # Walk up to 15 messages deep in the reply chain
                current = replied_to
                for _ in range(15):
                    reply_chain.insert(0, current)
                    if current.reference:
                        current = await ctx.channel.fetch_message(current.reference.message_id)
                    else:
                        break
            except:
                pass
        else:
            # No reply; get last 15 messages excluding the command message
            history = [msg async for msg in ctx.channel.history(limit=16)]
            reply_chain = [msg for msg in history if msg.id != ctx.message.id]
            reply_chain.reverse()  # make oldest first

        # Model selection
        content = content.strip()
        pos = content.find(" ")
        model = content[:pos].strip().lower()

        exists, models = await async_model_exists(model)

        if not exists:
            model = await database(ctx.author.id, "read", "ai_model")
        else:
            content = content[pos+1:]

        bot_message = await ctx.reply(embed=discord.Embed(title=f"AskAI [{model.upper()}]", description="Thinking...", color=helpers.bot_colour))
        
        message, audio = await askai_main(ctx.author, ctx.guild, model, content, image_link=image_link, message_history=reply_chain)

        if audio:
            pass  # You can play or send the audio
        else:
            await bot_message.edit(embed=message)

    # Slash
    @app_commands.command(
        name="askai", 
        description="Sends a prompt to an AI, limited to 2000 characters for a response."
    )
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(
        prompt="Prompt to the AI", 
        model="[Optional] What model to use, default is OpenAI-Large/GPT-4o, run #help askai for a list of all models", 
        image="[Optional] The image to use for vision", 
        hide="[Optional] Should the command be hidden from others?"
    )
    async def askai_slash(self, interaction: discord.Interaction, prompt: str, model: str = "", image: discord.Attachment = None, hide: bool = False):
        await interaction.response.defer(ephemeral=hide)

        if model == "":
            model = await database(interaction.user.id, "read", "ai_model")

        response, audio = await askai_main(interaction.user, interaction.guild, model, prompt, image_link=[image] if image else None, message_history=None)

        if audio:
            pass
        else:
            await interaction.followup.send(embed=response)

    # Context Menu defined in __init__ (Summarise)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def askai_summarise(self, interaction: discord.Interaction, message: discord.Message):
        await interaction.response.defer(ephemeral=True)

        model = "openai"

        try:
            image_url = message.attachments
            if not image_url:
                image_url = None
        except:
            image_url = None

        prompt = f":::Summarise and explain the message you are provided, Keep it short and brief, You may use bullet points::: {message.content}"

        # Essentially just a smart wrapper for askai
        resp, audio = await askai_main(interaction.user, interaction.guild, model, prompt, image_link=image_url)

        # Read the full context
        context_list = await database(interaction.user.id, "READ", "ai_context")

        # Remove the last item
        if context_list:
            context_list.pop(-1)

        # Write back the modified list
        await database(interaction.user.id, "WRITE", "ai_context", context_list)

        desc = resp.description

        fields_text = ""
        for field in resp.fields:
            fields_text += f"{field.name}: {field.value}\n"
        
        resp = desc + fields_text

        await interaction.followup.send(embed=discord.Embed(title="Summary", description=resp, color=helpers.bot_colour))

    # Context Menu defined in __init__ (Translate)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def askai_translate(self, interaction: discord.Interaction, message: discord.Message):
        await interaction.response.defer(ephemeral=True)

        model = "openai"

        try:
            image_url = message.attachments
        except:
            image_url = None

        prompt = f":::Translate the message you are provided to English. Do not summarise.::: {message.content}"

        # Essentially just a smart wrapper for askai
        resp, audio = await askai_main(interaction.user, interaction.guild, model, prompt, image_link=image_url)

        # Read the full context
        context_list = await database(interaction.user.id, "READ", "ai_context")

        # Remove the last item
        if context_list:
            context_list.pop(-1)

        # Write back the modified list
        await database(interaction.user.id, "WRITE", "ai_context", context_list)

        desc = resp.description

        fields_text = ""
        for field in resp.fields:
            fields_text += f"{field.name}: {field.value}\n"
        
        resp = desc + fields_text

        await interaction.followup.send(embed=discord.Embed(title="Translation", description=resp, color=helpers.bot_colour))

async def setup(bot: commands.Bot):
    await bot.add_cog(AskAI(bot))