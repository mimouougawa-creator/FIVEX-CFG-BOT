# FIVEX CFG Discord Bot

## Setup
1. Install Python 3.11 or newer.
2. Run: `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set `DISCORD_TOKEN` privately.
4. Start with `python bot.py`.

## Discord setup
- Create an application and bot in Discord Developer Portal.
- Enable the bot and invite it with `View Channels`, `Send Messages`, `Embed Links`, and `Attach Files`.
- Never share the bot token in chat or screenshots. If exposed, regenerate it immediately.

## Behavior
- Checks the configured public RSS feeds every 60 minutes by default.
- Routes matches to the 11 channel IDs in `bot.py`.
- Requires an Open Graph/Twitter preview image. If no preview image is found, it skips the item.
- Posts the original source link; it does not mirror/re-upload downloaded mods.
- Uses SQLite to avoid reposting the same URL.
- The provided footer banner is attached below each accepted post if the image file is present.

## Important limitations
This starter uses public feeds and keyword classification, not an exhaustive search of every website. Some resources may be missed or classified imperfectly. Review source permissions before downloading or redistributing anything. Keep the bot running on a hosting service for 24/7 operation.
