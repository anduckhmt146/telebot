"""One-time step: find your chat with the bot and save CHAT_ID to .env."""
import asyncio
import secrets

from aiohttp import ClientSession

import bot


async def main():
    token, _ = bot.settings()
    code = secrets.token_hex(3)  # proves the chat is yours, not a stranger's
    async with ClientSession() as session:
        client = bot.Bot(session, token)
        name = (await client.call("getMe"))["username"]
        print(f"Open https://t.me/{name}, press Start, then send this code: {code}")
        offset = 0
        for _ in range(12):  # about 5 minutes
            for update in await client.call("getUpdates", {"offset": offset, "timeout": 25}):
                offset = update["update_id"] + 1
                message = update.get("message", {})
                if message.get("text", "").strip() == code and message["chat"]["type"] == "private":
                    save(message["chat"]["id"])
                    print("Saved. Now run: python app.py")
                    return
    raise SystemExit("Timed out. Run this again.")


def save(chat_id):
    lines = [l for l in bot.ENV.read_text().splitlines() if not l.startswith("CHAT_ID=")] \
        if bot.ENV.exists() else []
    if not any(l.startswith("BOT_TOKEN=") for l in lines):
        lines.append(f"BOT_TOKEN={bot.settings()[0]}")
    bot.ENV.write_text("\n".join(lines + [f"CHAT_ID={chat_id}"]) + "\n")
    bot.ENV.chmod(0o600)


try:
    asyncio.run(main())
except bot.BotError as exc:
    raise SystemExit(f"Telegram: {exc}")
