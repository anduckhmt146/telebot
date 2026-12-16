"""Minimal Telegram Bot API client."""
import asyncio
import json
import os
from pathlib import Path

from aiohttp import ClientError, FormData

ENV = Path(__file__).resolve().parent / ".env"
MAX_CAPTION = 1024


class BotError(Exception):
    pass


def settings():
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))
    token = os.environ.get("BOT_TOKEN", "")
    if not token:
        raise SystemExit("Set BOT_TOKEN in .env (see .env.example).")
    return token, os.environ.get("CHAT_ID", "")


class Bot:
    def __init__(self, session, token, chat_id=""):
        self.session, self.chat_id = session, chat_id
        self.base = f"https://api.telegram.org/bot{token}/"

    async def call(self, method, data=None):
        try:
            async with self.session.post(self.base + method, data=data) as res:
                body = await res.json()
        except (ClientError, asyncio.TimeoutError, ValueError) as exc:
            # The exception text can contain the URL, which holds the token.
            raise BotError(f"request failed ({type(exc).__name__})") from None
        if not body.get("ok"):
            raise BotError(body.get("description", "unknown error"))
        return body["result"]

    async def send(self, text, files, as_file):
        kind = "document" if as_file else "photo"
        caption = text if files and len(text) <= MAX_CAPTION else ""
        if text and not caption:  # no images, or too long for a caption
            await self.call("sendMessage", {"chat_id": self.chat_id, "text": text})
        if not files:
            return

        form = FormData()
        form.add_field("chat_id", str(self.chat_id))
        if len(files) == 1:
            form.add_field(kind, files[0].getvalue(), filename=files[0].name)
            if caption:
                form.add_field("caption", caption)
            await self.call("send" + kind.title(), form)
            return

        media = [{"type": kind, "media": f"attach://f{i}"} for i in range(len(files))]
        if caption:
            media[0]["caption"] = caption
        form.add_field("media", json.dumps(media))
        for i, f in enumerate(files):
            form.add_field(f"f{i}", f.getvalue(), filename=f.name)
        await self.call("sendMediaGroup", form)
