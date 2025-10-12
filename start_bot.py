#!/usr/bin/env python3
"""
Запуск музичного бота для Telegram.
Цей скрипт використовується для запуску бота і може бути викликаний автоматично
через watchdog для забезпечення постійної роботи.
"""

import os
import sys
import logging
import time
import asyncio
from bot import setup_bot

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Перевіряємо наявність конфігураційного файлу
if not os.path.exists("config.ini"):
    logger.warning("Конфігураційний файл не знайдено. Запустіть спочатку setup_config.py")
    print("=" * 60)
    print("УВАГА: Конфігураційний файл не знайдено")
    print("Запустіть спочатку скрипт налаштування: python setup_config.py")
    print("=" * 60)
    sys.exit(1)

def check_configuration():
    """Перевіряє наявність всіх необхідних налаштувань."""
    import config as cfg
    
    required_settings = {
        "TELEGRAM_TOKEN": cfg.TELEGRAM_TOKEN,
        "SPOTIFY_CLIENT_ID": cfg.SPOTIFY_CLIENT_ID,
        "SPOTIFY_CLIENT_SECRET": cfg.SPOTIFY_CLIENT_SECRET
    }
    
    missing_settings = [setting for setting, value in required_settings.items() if not value]
    
    if missing_settings:
        logger.error(f"Відсутні необхідні налаштування: {', '.join(missing_settings)}")
        logger.error(f"Будь ласка, відредагуйте файл {cfg.CONFIG_FILE} і вкажіть необхідні значення")
        return False
    
    return True

def main():
    """Головна функція для запуску бота."""
    logger.info("Початок запуску бота")
    
    # Перевіряємо конфігурацію
    if not check_configuration():
        logger.error("Неможливо запустити бота через відсутність необхідних налаштувань")
        logger.info("Будь ласка, відредагуйте файл config.ini і спробуйте знову")
        sys.exit(1)
    
    try:
        # Запускаємо бота через функцію з основного файлу bot.py
        logger.info("Запуск бота...")
        setup_bot()
        
    except KeyboardInterrupt:
        logger.info("Бот зупинений користувачем")
    except Exception as e:
        logger.error(f"Помилка при запуску бота: {str(e)}")
        # Вихід з ненульовим кодом для watchdog
        sys.exit(1)
    
    logger.info("Бот завершив роботу")

if __name__ == "__main__":
    main()