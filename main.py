
import discord
from discord.ext import commands
from discord import app_commands
import logging
from dotenv import load_dotenv
from groq import AsyncGroq
import os

load_dotenv()


groq_client = AsyncGroq(
    api_key=os.getenv("GROQ_API_KEY")
)

MODEL = "openai/gpt-oss-20b"
token = os.getenv("DISCORD_TOKEN")

handler = logging.FileHandler(
    filename="discord.log",
    encoding="utf-8",
    mode="w"
)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

boring = "boring person"
cool = "cool person"
admin = "administrator"


# Logging

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}")

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} slash commands!")
    except Exception as e:
        print(f"Sync error: {e}")


# Welcomer

@bot.event
async def on_member_join(member):
    await member.send(f"Welcome to the server! {member.name}")


# Text filter

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    if "bad word" in message.content.lower():
        await message.delete()
        await message.channel.send(
            f"{message.author.mention} said a very bad word!"
        )

    await bot.process_commands(message)


# Bleep command

@bot.tree.command(name="bleep", description="Make the bot say a bad word")
async def bleep(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"{interaction.user.mention} wanted me to say this: bad word"
    )


# Assign role

@bot.tree.command(name="assign", description="Assign yourself the boring role")
@app_commands.guild_only()
async def assign(interaction: discord.Interaction):
    role = discord.utils.get(interaction.guild.roles, name=boring)

    if role:
        await interaction.user.add_roles(role)
        await interaction.response.send_message(
            f"{interaction.user.mention} is assigned {role}"
        )
    else:
        await interaction.response.send_message("Role doesn't exist")


# Remove role

@bot.tree.command(name="remove", description="Remove your boring role")
@app_commands.guild_only()
async def remove(interaction: discord.Interaction):
    role = discord.utils.get(interaction.guild.roles, name=boring)

    if role:
        await interaction.user.remove_roles(role)
        await interaction.response.send_message(
            f"{interaction.user.mention} is unassigned {role}"
        )
    else:
        await interaction.response.send_message("Role doesn't exist")


# Secret command

@bot.tree.command(name="secret", description="A secret command")
@app_commands.guild_only()
@app_commands.checks.has_role(boring)
async def secret(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"{interaction.user.mention} you are very boring"
    )


# Talk command

@bot.tree.command(name="talk", description="Make the bot say something")
async def talk(interaction: discord.Interaction, msg: str):
    await interaction.response.send_message(
        f"{interaction.user.mention} wants me to say: {msg}"
    )


# DM command

@bot.tree.command(name="dm", description="Make the bot DM you")
async def dm(interaction: discord.Interaction, msg: str):
    try:
        await interaction.user.send(f"You want me to say: {msg}")
        await interaction.response.send_message(
            "Check your DMs!", ephemeral=True
        )
    except discord.Forbidden:
        await interaction.response.send_message(
            "I couldn't DM you. Check your privacy settings.",
            ephemeral=True
        )


# Reply command

@bot.tree.command(name="reply", description="Make the bot reply to you")
async def reply(interaction: discord.Interaction):
    await interaction.response.send_message(
        f"{interaction.user.mention} not funny using me"
    )


# Poll command

@bot.tree.command(name="poll", description="Create a poll")
async def poll(interaction: discord.Interaction, question: str):
    embed = discord.Embed(
        title="New Poll",
        description=question
    )

    await interaction.response.send_message(embed=embed)

    poll_message = await interaction.original_response()

    await poll_message.add_reaction("👍")
    await poll_message.add_reaction("👎")


# Big remove command

@bot.tree.command(name="big_remove", description="Remove your administrator role")
@app_commands.guild_only()
@app_commands.checks.has_role(admin)
async def big_remove(interaction: discord.Interaction):
    big_role = discord.utils.get(interaction.guild.roles, name=admin)

    if big_role:
        await interaction.user.remove_roles(big_role)
        await interaction.response.send_message(
            f"{interaction.user.mention} removed {big_role}"
        )
    else:
        await interaction.response.send_message("Role doesn't exist")


# Members command

@bot.tree.command(name="members", description="Show server members")
@app_commands.guild_only()
@app_commands.checks.has_role(admin)
async def members(interaction: discord.Interaction):
    guild_members = interaction.guild.members

    member_names = [
        member.name for member in guild_members
    ]

    await interaction.response.send_message(
        f"Total members: {len(guild_members)}\n"
        f"Names: {', '.join(member_names[:20])}"
    )

@bot.tree.command(name="chat", description="Talk to AI")
async def chat(interaction: discord.Interaction, message: str):

    await interaction.response.defer()

    try:
        response = await groq_client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful AI assistant. do not use markdown.",
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            max_completion_tokens=1024
        )

        ai_message = response.choices[0].message.content

        await interaction.followup.send(ai_message)

    except Exception as e:
        print(f"Groq error: {e}")

        await interaction.followup.send(
            "Something went wrong with the AI!"
        )



# Slash command error handler

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: app_commands.AppCommandError
):
    if isinstance(error, app_commands.MissingRole):
        message = "You do not have permission to run this command!"

    else:
        print(f"Command error: {error}")
        message = "Something went wrong while running this command."

    if interaction.response.is_done():
        await interaction.followup.send(message, ephemeral=True)
    else:
        await interaction.response.send_message(
            message,
            ephemeral=True
        )


# Run bot

bot.run(token, log_handler=handler, log_level=logging.DEBUG)
