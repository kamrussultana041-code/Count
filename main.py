import os
import time
import discord
from aiohttp import web
from discord.ext import commands, tasks

# ================= CONFIG (SET IN RENDER ENV VARS) =================
BOT_TOKEN  = os.environ["BOT_TOKEN"].strip()
CHANNEL_ID = int(os.environ["CHANNEL_ID"].strip())
GAME_LINK  = os.environ.get("GAME_LINK", "https://www.roblox.com/").strip()
ROLE_PING  = os.environ.get("ROLE_PING", "@everyone").strip()

# Today, Dec 16, 2026 at 8:30 PM IST (15:00 UTC)
RELEASE_TS = 1797433200

intents = discord.Intents.default()
intents.message_content = True


class CountdownBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        self.web_runner = None

    async def setup_hook(self):
        # Lightweight HTTP server required by Render Free Web Service
        app = web.Application()
        app.router.add_get("/", lambda request: web.Response(text="Fort Redfield Countdown Bot is online."))
        self.web_runner = web.AppRunner(app)
        await self.web_runner.setup()
        port = int(os.environ.get("PORT", 10000))
        site = web.TCPSite(self.web_runner, "0.0.0.0", port)
        await site.start()
        print(f"Render health server listening on port {port}")


bot = CountdownBot()
countdown_msg = None
sent_milestones = set()
launched = False
ping_mentions = discord.AllowedMentions(everyone=True, roles=True)


def build_countdown_embed(remaining_sec: int) -> discord.Embed:
    if remaining_sec <= 0:
        embed = discord.Embed(
            title="🚀 FORT REDFIELD: MILITARY ROLEPLAY IS NOW LIVE!",
            description=(
                "The gates are **OFFICIALLY OPEN**!\n\n"
                f"🎮 **Play Now:** {GAME_LINK}\n"
                "🛡️ Report to **Main Gate** for MP checks or **TRADOC** for Basic Training!"
            ),
            color=0x2ECC71,
        )
        embed.set_footer(text="Fort Redfield High Command • Launch Day")
        return embed

    hrs, rem = divmod(remaining_sec, 3600)
    mins, secs = divmod(rem, 60)

    embed = discord.Embed(
        title="🇬🇧 FORT REDFIELD — OFFICIAL RELEASE COUNTDOWN",
        description=(
            f"Fort Redfield launches **TODAY at <t:{RELEASE_TS}:t>** (<t:{RELEASE_TS}:R>)!\n\n"
            f"⏳ **Time Remaining:** `{hrs:02d}h : {mins:02d}m : {secs:02d}s`\n"
            "🎖️ **Featured Systems:** British Military RP, RMP Checkpoints, TRADOC Toolkit, House of Commons & Black Market\n\n"
            "Get ready to deploy the moment the gates open!"
        ),
        color=0xF1C40F,
    )
    embed.set_footer(text="Updates live • Release set for 8:30 PM IST")
    return embed


@tasks.loop(seconds=20)
async def release_watcher():
    global countdown_msg, launched

    channel = bot.get_channel(CHANNEL_ID)
    if channel is None:
        try:
            channel = await bot.fetch_channel(CHANNEL_ID)
        except Exception as err:
            print(f"Could not fetch channel {CHANNEL_ID}: {err}")
            return

    remaining = int(RELEASE_TS - time.time())

    if countdown_msg is None:
        countdown_msg = await channel.send(
            content=f"{ROLE_PING} **Fort Redfield releases TODAY at 8:30 PM IST (<t:{RELEASE_TS}:R>)!**",
            embed=build_countdown_embed(remaining),
            allowed_mentions=ping_mentions,
        )
    else:
        try:
            await countdown_msg.edit(embed=build_countdown_embed(remaining))
        except discord.HTTPException:
            pass

    for mins_left, label in [(30, "30 MINUTES"), (15, "15 MINUTES"), (5, "5 MINUTES"), (1, "1 MINUTE")]:
        if 0 < remaining <= mins_left * 60 and mins_left not in sent_milestones:
            sent_milestones.add(mins_left)
            await channel.send(
                content=f"🚨 {ROLE_PING} **ONLY {label} LEFT** until **Fort Redfield** launches (<t:{RELEASE_TS}:R>)! Get Roblox ready!",
                allowed_mentions=ping_mentions,
            )

    if remaining <= 0 and not launched:
        launched = True
        await channel.send(
            content=f"🚨 {ROLE_PING} **FORT REDFIELD IS OFFICIALLY RELEASED!** 🚀",
            embed=build_countdown_embed(0),
            allowed_mentions=ping_mentions,
        )
        release_watcher.stop()


@release_watcher.before_loop
async def before_watcher():
    await bot.wait_until_ready()


@bot.command()
async def countdown(ctx):
    remaining = int(RELEASE_TS - time.time())
    await ctx.send(embed=build_countdown_embed(remaining))


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} | Target: 8:30 PM IST ({RELEASE_TS})")
    if not release_watcher.is_running():
        release_watcher.start()


bot.run(BOT_TOKEN)
