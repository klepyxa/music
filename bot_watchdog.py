#!/usr/bin/env python3
"""
Bot Watchdog - скрипт для забезпечення постійної роботи Telegram-бота.
Постійно перевіряє, чи бот працює, і перезапускає його, якщо він зупинився.
"""

import os
import sys
import time
import logging
import subprocess
import signal
import datetime

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger('bot_watchdog')

# Шлях до файлу бота
BOT_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'start_bot.py')

def is_process_running(process):
    """Перевіряє, чи процес все ще працює."""
    if process is None:
        return False
    return process.poll() is None

def start_bot():
    """Запускає бота як окремий процес і повертає дескриптор процесу."""
    logger.info("Запуск бота...")
    
    # Перевіряємо наявність файлу конфігурації
    if not os.path.exists("config.ini"):
        logger.error("Файл конфігурації config.ini не знайдено! Запустіть спочатку setup_config.py")
        return None
    
    # Запускаємо бота
    process = subprocess.Popen(
        [sys.executable, BOT_SCRIPT],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    logger.info(f"Бот запущено з PID {process.pid}")
    return process

def log_process_output(process):
    """Записує вивід процесу в логи."""
    if process.stdout:
        stdout_line = process.stdout.readline()
        if stdout_line:
            logger.info(f"Bot stdout: {stdout_line.strip()}")
            
    if process.stderr:
        stderr_line = process.stderr.readline()
        if stderr_line:
            logger.error(f"Bot stderr: {stderr_line.strip()}")

def main():
    """Основна функція для моніторингу і перезапуску бота."""
    logger.info("Запуск системи моніторингу бота")
    
    # Налаштування контролю
    bot_process = None
    last_restart = datetime.datetime.now()
    restarts_count = 0
    max_restarts_per_hour = 5
    
    # Налаштування обробників сигналів для коректного виходу
    def signal_handler(sig, frame):
        logger.info("Отримано сигнал завершення, зупиняю бота...")
        if bot_process and is_process_running(bot_process):
            bot_process.terminate()
            bot_process.wait(timeout=5)
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Перший запуск бота
        bot_process = start_bot()
        restarts_count += 1
        
        # Головний цикл моніторингу
        while True:
            # Перевіряємо, чи процес все ще працює
            if not is_process_running(bot_process):
                logger.warning("Виявлено, що бот зупинився! Перезапуск...")
                
                # Перевіряємо, чи не занадто часто відбуваються перезапуски
                now = datetime.datetime.now()
                if (now - last_restart).total_seconds() < 3600:  # 1 година
                    restarts_count += 1
                else:
                    # Скидаємо лічильник перезапусків, якщо пройшла година
                    restarts_count = 1
                    
                # Якщо занадто багато перезапусків, чекаємо деякий час
                if restarts_count > max_restarts_per_hour:
                    logger.error(f"Занадто багато перезапусків ({restarts_count}). Чекаю 10 хвилин перед наступною спробою.")
                    time.sleep(600)  # 10 хвилин
                    restarts_count = 1
                
                # Перезапускаємо бота
                bot_process = start_bot()
                last_restart = now
            
            # Читаємо вивід бота
            log_process_output(bot_process)
            
            # Трохи чекаємо перед наступною перевіркою
            time.sleep(5)
    
    except Exception as e:
        logger.error(f"Помилка в watchdog: {str(e)}")
        if bot_process and is_process_running(bot_process):
            bot_process.terminate()
            
    finally:
        logger.info("Watchdog завершує роботу")
        if bot_process and is_process_running(bot_process):
            bot_process.terminate()

if __name__ == "__main__":
    main()