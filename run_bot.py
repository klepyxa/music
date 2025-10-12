#!/usr/bin/env python3
import asyncio
import logging
import os
from bot import main
import sys

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.WARNING  # Тільки попередження та помилки
)
logger = logging.getLogger(__name__)

if __name__ == '__main__':
    try:
        # Check if TELEGRAM_TOKEN is set
        from config import TELEGRAM_TOKEN
        if not TELEGRAM_TOKEN:
            print("Error: TELEGRAM_TOKEN environment variable is not set.")
            print("Please set it and try again.")
            sys.exit(1)

        print(f"TELEGRAM_TOKEN available: {bool(TELEGRAM_TOKEN)}")
        print(f"TELEGRAM_TOKEN length: {len(TELEGRAM_TOKEN)}")
        print("Starting bot...")
        
        # Run the bot using asyncio.run() to handle the async main function
        asyncio.run(main())
        
    except KeyboardInterrupt:
        print("\nBot stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error running bot: {str(e)}")
        sys.exit(1)