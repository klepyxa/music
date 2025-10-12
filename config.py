
import logging

# Setup logger
logger = logging.getLogger(__name__)

# Telegram Bot Token
TELEGRAM_TOKEN = '8136007548:AAFhmUHiiBVeXwRA8M2NIdu4LId26-99N1I'

# Spotify API Credentials  
SPOTIFY_CLIENT_ID = 'e14d033ea48e46fdb0234b0a726245c6'  # Optional
SPOTIFY_CLIENT_SECRET = 'cf2ddacb188047eabf18835956f823cf'  # Optional

# Music Recognition API Keys
SHAZAM_API_KEY = 'fc7643cf59mshaffcf46f2e32e5ap19886ejsn7042f34a4e23'
AUDD_API_KEY = 'eb021d1c125cd3b879f9289e7365616c'

# Settings with default values
MAX_TELEGRAM_FILE_SIZE = 52428800  # 50MB
DEFAULT_AUDIO_FORMAT = 'mp3'
MAX_DURATION_MINUTES = 30
TEMP_DIR = 'temp_downloads'
SUPPORTED_PLATFORMS_STR = 'youtube,soundcloud,spotify,tiktok'
SUPPORTED_PLATFORMS = [platform.strip() for platform in SUPPORTED_PLATFORMS_STR.split(',')]

# Create temp directory if it doesn't exist
import os
if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

# Command descriptions for bot help
COMMANDS = {
    "start": "Start the bot and get welcome message",
    "help": "Show available commands and usage information",
    "about": "Show information about the bot",
    "stats": "View your download statistics",
}

# Error messages
ERROR_MESSAGES = {
    "invalid_url": "❌ Спробуй ще раз якщо не працює напиши розробнику @klewy1.",
    "download_failed": "❌ Failed to download the audio. Please try again later or with a different link.",
    "unsupported_platform": "❌ Unsupported platform. Currently, I support YouTube, SoundCloud, and Spotify links.",
    "file_too_large": "❌ The audio file is too large to send via Telegram (max 50MB). Try a shorter audio.",
    "duration_too_long": f"❌ Audio longer than {MAX_DURATION_MINUTES} minutes cannot be downloaded.",
}
