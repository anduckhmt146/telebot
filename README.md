# Send to my Telegram

A local web page that sends text and images to you through your own Telegram bot.

## Setup (once)

1. In Telegram, message `@BotFather`, send `/newbot` and copy the token.
2. Copy `.env.example` to `.env` and set `BOT_TOKEN`.
3. Install and link your chat:

       python3 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt
       python setup_chat.py

## Run

    source .venv/bin/activate
    python app.py

Open http://127.0.0.1:8001. Paste, drag or pick up to 10 images (50 MB total), add text, press Send.
Messages arrive in your chat with the bot. Forward them to Saved Messages if you want them there.

## Keep private

The token in `.env` controls the bot. If it leaks, send `/revoke` to `@BotFather`.
The server has no password and only listens on your own computer.

## Daily message on Render (free web service)

`server.py` sends `daily_message.txt` with a random image at 07:00 GMT+7 (change with `SEND_TIME`).
Set `BOT_TOKEN` and `CHAT_ID` in Render.

A free service sleeps after 15 minutes without requests, so point an uptime monitor at its URL every 10 minutes.
If the service is down at 07:00, that day's message is skipped.
