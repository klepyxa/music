#!/bin/bash
while true; do
    python3 run_bot.py >> bot.log 2>&1
    echo "[$(date)] Bot restarting in 5 seconds..." >> bot.log
    sleep 5
done
