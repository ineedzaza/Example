import discord
from discord.ext import commands
import asyncio
import os
import subprocess

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="afx ", intents=intents)

# Temp folder for processed files
TEMP_DIR = "temp"
os.makedirs(TEMP_DIR, exist_ok=True)

def run_ffmpeg(input_file, output_file, filters, audio_filters):
    """Run ffmpeg with given filters."""
    cmd = ["ffmpeg", "-y", "-i", input_file]

    if filters:
        cmd += ["-vf", ",".join(filters)]
    if audio_filters:
        cmd += ["-af", ",".join(audio_filters)]

    cmd.append(output_file)
    subprocess.run(cmd, check=True)

@bot.command()
async def video(ctx, *args):
    """
    Example:
    afx video invert hue=180 brightness=0.2 contrast=0.8 flipx rotate=90 swirl=5 fisheye=2 lut=look.cube
    """
    if not ctx.message.attachments:
        await ctx.send("Please upload a video or audio file with the command.")
        return

    file = ctx.message.attachments[0]
    input_path = os.path.join(TEMP_DIR, file.filename)
    output_path = os.path.join(TEMP_DIR, "output_" + file.filename)

    await file.save(input_path)

    # Collect filters
    video_filters = []
    audio_filters = []

    for arg in args:
        if arg == "invert":
            video_filters.append("negate")
        elif arg.startswith("hue="):
            value = arg.split("=")[1]
            video_filters.append(f"hue=h={value}")
        elif arg.startswith("brightness="):
            v = float(arg.split("=")[1])
            video_filters.append(f"eq=brightness={v}")
        elif arg.startswith("contrast="):
            v = float(arg.split("=")[1])
            video_filters.append(f"eq=contrast={v}")
        elif arg.startswith("saturation="):
            v = float(arg.split("=")[1])
            video_filters.append(f"eq=saturation={v}")
        elif arg == "flipx":
            video_filters.append("hflip")
        elif arg == "flipy":
            video_filters.append("vflip")
        elif arg.startswith("rotate="):
            v = float(arg.split("=")[1])
            video_filters.append(f"rotate={v}*PI/180")
        elif arg.startswith("swirl="):
            v = float(arg.split("=")[1])
            video_filters.append(f"swirl={v}")
        elif arg.startswith("fisheye="):
            v = float(arg.split("=")[1])
            video_filters.append(f"lenscorrection=k1={v}:k2=0")
        elif arg.startswith("lut="):
            lutfile = arg.split("=")[1]
            video_filters.append(f"lut3d={lutfile}")

        # --- Audio filters ---
        elif arg.startswith("volume="):
            v = float(arg.split("=")[1])
            audio_filters.append(f"volume={v}")
        elif arg.startswith("speed="):
            v = float(arg.split("=")[1])
            audio_filters.append(f"atempo={v}")
        elif arg.startswith("pitch="):
            st = int(arg.split("=")[1])
            factor = 2 ** (st / 12)
            audio_filters.append(f"asetrate=44100*{factor},aresample=44100")
        elif arg == "reverse":
            audio_filters.append("areverse")
        elif arg.startswith("bass="):
            v = float(arg.split("=")[1])
            audio_filters.append(f"bass=g={v}")
        elif arg.startswith("mid="):
            v = float(arg.split("=")[1])
            audio_filters.append(f"equalizer=f=1000:t=q:w=1:g={v}")
        elif arg.startswith("treble="):
            v = float(arg.split("=")[1])
            audio_filters.append(f"treble=g={v}")

    # Run ffmpeg
    try:
        run_ffmpeg(input_path, output_path, video_filters, audio_filters)
        await ctx.send(file=discord.File(output_path))
    except Exception as e:
        await ctx.send(f"Processing error: {e}")

    # Cleanup
    os.remove(input_path)
    if os.path.exists(output_path):
        os.remove(output_path)

bot.run("YOUR_DISCORD_BOT_TOKEN")
