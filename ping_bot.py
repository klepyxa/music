"""
Скрипт для підтримки роботи бота через періодичні пінги.
Запускається в окремому потоці і періодично виконує запити до веб-сервера keep_alive,
щоб підтримувати бота активним.
"""

import threading
import time
import logging
import requests

# Налаштування логування
logging.basicConfig(level=logging.INFO,
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("ping_bot")

def ping_server():
    """Виконує запит до локального веб-сервера, щоб підтримувати його активним."""
    url = "http://localhost:8080/health"
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            logger.info("Ping successful")
        else:
            logger.warning(f"Ping failed with status code: {response.status_code}")
    except Exception as e:
        logger.error(f"Ping error: {str(e)}")

def start_pinger():
    """Запускає pinger в окремому потоці."""
    def run_pinger():
        logger.info("Starting pinger thread")
        while True:
            try:
                ping_server()
            except Exception as e:
                logger.error(f"Pinger error: {str(e)}")
            
            # Пінг кожні 5 хвилин
            time.sleep(300)
    
    t = threading.Thread(target=run_pinger)
    t.daemon = True
    t.start()
    logger.info("Pinger thread started")