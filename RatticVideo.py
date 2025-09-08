import discord
from discord.ext import commands
import asyncio
import os
import tempfile
import subprocess

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="rv!", intents=intents)

# Keep track of layers per user (max 100)
user_layers = {}

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user}")

@bot.command()
async def addlayer(ctx, start: float = 0.0, end: float = 10.0, hue: int = 0, saturation: int = 0):
    """
    Add a layer with uploaded video/image/audio.
    Example: rv!addlayer 0 5 180 50
    """
    if not ctx.message.attachments:
        await ctx.send("📂 Please attach a video/image/audio file with this command.")
        return

    if ctx.author.id not in user_layers:
        user_layers[ctx.author.id] = []

    if len(user_layers[ctx.author.id]) >= 100:
        await ctx.send("❌ Maximum of 100 layers reached.")
        return

    # Save uploaded file
    attachment = ctx.message.attachments[0]
    temp_dir = tempfile.mkdtemp()
    file_path = os.path.join(temp_dir, attachment.filename)
    await attachment.save(file_path)

    layer = {
        "source": file_path,
        "start": start,
        "end": end,
        "effects": {
            "hue": hue,
            "saturation": saturation,
            # extend with fisheye, mirror, shake, swirl, tile, invert, waves etc.
        },
        "keyframes": [
            {"time": start, "props": {"hue": 0}},
            {"time": (start+end)/2, "props": {"hue": hue}},
            {"time": end, "props": {"hue": 360}}
        ]
    }

    user_layers[ctx.author.id].append(layer)
    await ctx.send(f"✅ Layer added. Total layers: {len(user_layers[ctx.author.id])}")

@bot.command()
async def render(ctx, duration: float = 10.0):
    """
    Render final video with all user layers.
    Example: rv!render 15
    """
    if ctx.author.id not in user_layers or not user_layers[ctx.author.id]:
        await ctx.send("⚠️ No layers to render.")
        return

    layers = user_layers[ctx.author.id]
    temp_dir = tempfile.mkdtemp()
    output_path = os.path.join(temp_dir, "output.mp4")

    # Save layers.json (to be read by ratticvideo JS script)
    layers_json = os.path.join(temp_dir, "layers.json")
    import json
    with open(layers_json, "w") as f:
        json.dump(layers, f)

    # Call ratticvideo renderer (Node.js script)
    js_script = """
    const fs = require("fs");
    const { RatticVideo } = require("ratticvideo");

    (async () => {
        const ctx = require("gl")(640, 360, { preserveDrawingBuffer: true });
        const rv = new RatticVideo(ctx);

        const layers = JSON.parse(fs.readFileSync(process.argv[2]));
        for (const layer of layers) {
            rv.addLayer(layer);
        }

        const blob = await rv.render({
            width: 640,
            height: 360,
            duration: parseFloat(process.argv[3]),
            framerate: 30
        });

        fs.writeFileSync(process.argv[4], Buffer.from(await blob.arrayBuffer()));
    })();
    """

    js_file = os.path.join(temp_dir, "render.js")
    with open(js_file, "w") as f:
        f.write(js_script)

    # Run node to render video
    cmd = ["node", js_file, layers_json, str(duration), output_path]
    process = await asyncio.create_subprocess_exec(*cmd)
    await process.communicate()

    await ctx.send("🎬 Rendering complete!", file=discord.File(output_path))

    # Clear layers after rendering
    user_layers[ctx.author.id] = []

bot.run("YOUR_DISCORD_BOT_TOKEN")
