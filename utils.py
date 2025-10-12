import os
import shutil
import logging
import time
from config import TEMP_DIR

logger = logging.getLogger(__name__)

def format_file_size(size_bytes):
    """Format file size from bytes to human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"

def cleanup_temp_files(file_path=None, max_age_minutes=30):
    """Clean up temporary files.
    
    Args:
        file_path: Specific file to delete
        max_age_minutes: Delete files older than this many minutes
    """
    try:
        # Delete specific file if provided
        if file_path:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    logger.debug(f"Removed temporary file: {file_path}")
                # Also try to remove the .mp3 version if it exists
                mp3_path = f"{file_path}.mp3"
                if os.path.exists(mp3_path):
                    os.remove(mp3_path)
                    logger.debug(f"Removed MP3 file: {mp3_path}")
            except Exception as e:
                logger.error(f"Error removing specific file {file_path}: {str(e)}")
        
        # Clean up old files in the temp directory
        if os.path.exists(TEMP_DIR):
            current_time = time.time()
            for filename in os.listdir(TEMP_DIR):
                file_path = os.path.join(TEMP_DIR, filename)
                try:
                    # Skip if not a file
                    if not os.path.isfile(file_path):
                        continue
                        
                    # Check file age
                    file_age_minutes = (current_time - os.path.getmtime(file_path)) / 60
                    if file_age_minutes > max_age_minutes:
                        os.remove(file_path)
                        logger.debug(f"Removed old file: {file_path} (age: {file_age_minutes:.1f} minutes)")
                except Exception as e:
                    logger.error(f"Error removing old file {file_path}: {str(e)}")
            
            logger.debug(f"Completed cleanup of files older than {max_age_minutes} minutes in {TEMP_DIR}")
    except Exception as e:
        logger.error(f"Error in cleanup_temp_files: {str(e)}")

def clear_temp_directory():
    """Clear all files in the temporary directory."""
    try:
        if os.path.exists(TEMP_DIR):
            for filename in os.listdir(TEMP_DIR):
                file_path = os.path.join(TEMP_DIR, filename)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                    elif os.path.isdir(file_path):
                        shutil.rmtree(file_path)
                except Exception as e:
                    logger.error(f"Error removing {file_path}: {str(e)}")
            
            logger.info(f"Cleared temporary directory: {TEMP_DIR}")
    
    except Exception as e:
        logger.error(f"Error clearing temporary directory: {str(e)}")
