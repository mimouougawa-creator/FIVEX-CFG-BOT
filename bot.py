import os, re, json, sqlite3, asyncio, logging
from urllib.parse import urlparse
import aiohttp
import discord
from discord.ext import commands, tasks
from bs4 import BeautifulSoup
import feedparser

logging.basicConfig(level=logging.INFO)
TOKEN = os.getenv("DISCORD_TOKEN")
SCAN_MINUTES = int(os.getenv("SCAN_MINUTES", "60"))
DB = "seen.sqlite3"
BANNER = "assets/footer_banner.jpg"

CHANNELS = {
    "sound": 1582155190423916635,
    "citizen": 1582155220421574746,
    "crosshair": 1582155294283145408,
    "bloodfx": 1582358380335468545,
    "kill-effect": 1582358532487905400,
    "tracers": 1582172083667083337,
    "custom-sound": 1582155141161812099,
    "skin-mk2": 1582155668696334396,
    "combat-skin": 1582155740808740894,
    "ap-skin": 1582155818948890675,
    "other-skin": 1582155854512267334,
}

# Public feeds only. The bot shares source links; it does not re-upload paid or protected files.
FEEDS = [
    "https://forum.cfx.re/c/development/releases/ 하", # placeholder removed safely below
    "https://forum.cfx.re/c/development/releases/7.rss",
    "https://forum.cfx.re/c/releases/7.rss",
    "https://github.com/topics/fivem.atom",
]
FEEDS = [x for x in FEEDS if " " not in x]

TERMS = {
 "sound": ["sound", "audio", "engine sound", "weapon sound"],
 "citizen": ["citizen", "fivem resource", "client resource"],
 "crosshair": ["crosshair", "reticle"],
 "bloodfx": ["bloodfx", "blood fx", "blood effect"],
 "kill-effect": ["kill effect", "kill-effect"],
 "tracers": ["tracer", "tracers"],
 "custom-sound": ["custom sound", "custom-sounds"],
 "skin-mk2": ["mk2 skin", "mk2 weapon skin"],
 "combat-skin": ["combat skin"],
 "ap-skin": ["ap pistol skin", "ap skin"],
 "other-skin": ["weapon skin", "gun skin", "skin pack"],
}

def init_db():
    with sqlite3.connect(DB) as c:
        c.execute("CREATE TABLE IF NOT EXISTS seen (url TEXT PRIMARY KEY)")

def already_seen(url):
    with sqlite3.connect(DB) as c:
        return c.execute("SELECT 1 FROM seen WHERE url=?", (url,)).fetchone() is not None

def mark_seen(url):
    with sqlite3.connect(DB) as c:
        c.execute("INSERT OR IGNORE INTO seen(url) VALUES(?)", (url,))

def classify(text):
    low = text.lower()
    scores = {k: sum(1 for term in terms if term in low) for k, terms in TERMS.items()}
    key = max(scores, key=scores.get)
    return key if scores[key] else None

async def page_image(session, url):
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=15), headers={"User-Agent":"FIVEX-CFG-Bot/1.0"}) as r:
            if r.status != 200 or "text/html" not in r.headers.get("Content-Type",""):
                return None
            html = await r.text(errors="ignore")
        soup = BeautifulSoup(html, "html.parser")
        for attr, val in [("property","og:image"),("name","twitter:image")]:
            tag = soup.find("meta", attrs={attr:val})
            if tag and tag.get("content"):
                img = tag["content"].strip()
                if img.startswith("https://") or img.startswith("http://"):
                    return img
    except Exception:
        return None
    return None

async def collect(session):
    items=[]
    for feed_url in FEEDS:
        try:
            async with session.get(feed_url, timeout=aiohttp.ClientTimeout(total=20)) as r:
                if r.status != 200: continue
                raw=await r.text()
            parsed=feedparser.parse(raw)
            for entry in parsed.entries[:30]:
                title=BeautifulSoup(entry.get("title",""),"html.parser").get_text(" ",strip=True)
                link=entry.get("link","")
                summary=BeautifulSoup(entry.get("summary",""),"html.parser").get_text(" ",strip=True)
                if not link.startswith("http"): continue
                channel=classify(title+" "+summary)
                if channel: items.append((channel,title,summary[:350],link))
        except Exception as e:
            logging.warning("Feed failed %s: %s", feed_url, e)
    return items

intents=discord.Intents.default()
bot=commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    init_db()
    logging.info("Logged in as %s", bot.user)
    if not scanner.is_running(): scanner.start()

@tasks.loop(minutes=SCAN_MINUTES)
async def scanner():
    async with aiohttp.ClientSession(headers={"User-Agent":"FIVEX-CFG-Bot/1.0"}) as session:
        items=await collect(session)
        for key,title,summary,url in items:
            if already_seen(url): continue
            image_url=await page_image(session,url)
            # User requirement: no genuine preview image => do not publish.
            if not image_url: 
                mark_seen(url)
                continue
            channel=bot.get_channel(CHANNELS[key])
            if channel is None:
                try: channel=await bot.fetch_channel(CHANNELS[key])
                except Exception: continue
            embed=discord.Embed(title=title[:250], description=(summary or "Public resource/source link.")[:1000], url=url, color=0x202020)
            embed.set_image(url=image_url)
            embed.add_field(name="Source / Download", value=f"[Open original source]({url})", inline=False)
            try:
                if os.path.exists(BANNER):
                    await channel.send(embed=embed, file=discord.File(BANNER, filename="fivex-footer.jpg"))
                    # Attach the requested fixed image below the embed as a separate message.
                    await channel.send(file=discord.File(BANNER, filename="fivex-footer.jpg"))
                else:
                    await channel.send(embed=embed)
                mark_seen(url)
                await asyncio.sleep(2)
            except discord.Forbidden:
                logging.error("Missing Send Messages / Embed Links permission in %s", key)
            except Exception:
                logging.exception("Could not publish %s", url)

@scanner.before_loop
async def before_scan():
    await bot.wait_until_ready()

if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("Set DISCORD_TOKEN in .env or hosting secrets.")
    bot.run(TOKEN)
