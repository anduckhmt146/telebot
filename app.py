"""Local web page that sends text and images to you through your Telegram bot."""
import io
from pathlib import Path

from aiohttp import ClientSession, web

import bot

ROOT = Path(__file__).resolve().parent
HOST, PORT = "127.0.0.1", 8001
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
MAX_IMAGES = 10  # one Telegram album
MAX_UPLOAD = 50 * 1024 * 1024  # Bot API limit
MAX_PHOTO = 10 * 1024 * 1024  # larger images can only be sent as files
BOT = web.AppKey("bot", object)


def needs_file(f):
    photo_types = (".jpg", ".jpeg", ".png", ".webp")
    return f.getbuffer().nbytes > MAX_PHOTO or not f.name.lower().endswith(photo_types)


def error(message, status=400):
    return web.json_response({"error": message}, status=status)


@web.middleware
async def local_only(request, handler):
    # Stops other websites from using this server through your browser.
    if request.host not in ALLOWED_HOSTS:
        return error("Forbidden host.", 403)
    if request.method == "POST" and request.headers.get("X-Requested-With") != "telebot":
        return error("Forbidden request.", 403)
    return await handler(request)


async def index(request):
    return web.FileResponse(ROOT / "index.html")


async def send(request):
    text, as_file, files, total = "", False, [], 0
    async for part in await request.multipart():
        if part.name == "text":
            text = (await part.text()).strip()
        elif part.name == "as_file":
            as_file = await part.text() == "1"
        elif part.name == "images":
            if not part.headers.get("Content-Type", "").startswith("image/"):
                return error("Only images can be attached.")
            data = io.BytesIO()
            while chunk := await part.read_chunk():
                data.write(chunk)
                total += len(chunk)
                if total > MAX_UPLOAD:
                    return error("Images are over 50 MB in total.", 413)
            data.seek(0)
            data.name = Path(part.filename or "image.jpg").name
            files.append(data)

    if not text and not files:
        return error("Write something or add an image.")
    if len(files) > MAX_IMAGES:
        return error(f"At most {MAX_IMAGES} images at once.")
    try:
        await request.app[BOT].send(text, files, as_file or any(map(needs_file, files)))
    except bot.BotError as exc:  # show Telegram's reason on the page
        return error(f"Telegram: {exc}", 502)
    return web.json_response({"ok": True})


def create_app(sender):
    app = web.Application(middlewares=[local_only], client_max_size=MAX_UPLOAD + 1024 * 1024)
    app[BOT] = sender
    app.add_routes([web.get("/", index), web.post("/send", send)])
    return app


async def bot_app():
    token, chat_id = bot.settings()
    if not chat_id:
        raise SystemExit("No chat yet. Run: python setup_chat.py")
    session = ClientSession()
    app = create_app(bot.Bot(session, token, chat_id))

    async def close(_):
        await session.close()

    app.on_cleanup.append(close)
    return app


if __name__ == "__main__":
    web.run_app(bot_app(), host=HOST, port=PORT)
