from app import app
from keep_alive import start_keep_alive
from ping_bot import start_pinger
import logging
import os

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.DEBUG
)
logger = logging.getLogger(__name__)

# Запускаємо keep-alive сервіс для забезпечення постійної роботи
start_keep_alive()

# Запускаємо pinger для підтримки бота активним
start_pinger()

# For Gunicorn compatibility
app  # This line is needed for Gunicorn to find the app variable
