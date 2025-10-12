#!/bin/bash
source .env
cd ~/telegram_music_bot
while true; do
    python3 run_bot.py
    echo "Bot stopped, restarting in 10 seconds..."
    sleep 10
done
