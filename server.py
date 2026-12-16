"""Render web service: a health page plus a built-in daily schedule.

It deliberately has no send form, because the address is public.
"""
import asyncio
import os
from datetime import datetime, timedelta, timezone

from aiohttp import web

import bot
import daily

ZONE = timezone(timedelta(hours=7))  # GMT+7


def next_run(now, send_time):
    hour, minute = map(int, send_time.split(":"))
    run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return run if run > now else run + timedelta(days=1)


async def send_with_retries():
    for attempt in range(1, 4):
        try:
            await daily.main()
            return
        except Exception as exc:  # the schedule must survive a failed send
            print(f"Attempt {attempt} failed: {type(exc).__name__}: {exc}")
            await asyncio.sleep(60)


async def scheduler(send_time):
    while True:
        run = next_run(datetime.now(ZONE), send_time)
        print(f"Next message: {run:%F %H:%M} GMT+7")
        while (left := (run - datetime.now(ZONE)).total_seconds()) > 0:
            await asyncio.sleep(min(left, 30))
        await send_with_retries()


async def health(request):
    return web.Response(text="ok")


async def schedule_context(app):
    task = asyncio.create_task(scheduler(app["send_time"]))
    yield
    task.cancel()


def create_app(send_time):
    next_run(datetime.now(ZONE), send_time)  # fail now if the time is invalid
    app = web.Application()
    app["send_time"] = send_time
    app.cleanup_ctx.append(schedule_context)
    app.router.add_get("/", health)
    return app


if __name__ == "__main__":
    _, chat_id = bot.settings()  # exits if BOT_TOKEN is missing
    if not chat_id:
        raise SystemExit("CHAT_ID is not set.")
    web.run_app(
        create_app(os.environ.get("SEND_TIME", "07:00")),
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "10000")),
    )
