"""Send daily_message.txt plus a random image. Scheduled by render.yaml."""
import asyncio
import io
import sys
from pathlib import Path

from aiohttp import ClientError, ClientSession, ClientTimeout

import bot

ROOT = Path(__file__).resolve().parent
IMAGE_URL = "https://picsum.photos/1280/800"  # random photo


async def random_image(session):
    try:
        async with session.get(IMAGE_URL, raise_for_status=True) as res:
            image = io.BytesIO(await res.read())
    except (ClientError, asyncio.TimeoutError) as exc:
        print(f"No image ({type(exc).__name__}), sending text only.")
        return []
    image.name = "random.jpg"
    return [image]


async def main():
    token, chat_id = bot.settings()
    if not chat_id:
        sys.exit("CHAT_ID is not set.")
    text = (ROOT / "daily_message.txt").read_text().strip()
    async with ClientSession(timeout=ClientTimeout(total=60)) as session:
        files = await random_image(session)
        await bot.Bot(session, token, chat_id).send(text, files, False)
    print(f"Sent (image: {bool(files)}).")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except bot.BotError as exc:
        sys.exit(f"Telegram: {exc}")
