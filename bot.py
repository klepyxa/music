import asyncio
import logging
import os
import re
import subprocess
import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

from config import (
    TELEGRAM_TOKEN,
    TEMP_DIR,
    ERROR_MESSAGES,
    SHAZAM_API_KEY,
    AUDD_API_KEY
)
from downloader import (
    download_from_youtube,
    download_from_soundcloud,
    download_from_spotify,
    download_from_tiktok,
    search_soundcloud,
    recognize_music,
    cleanup_temp_files,
    is_valid_url,
    detect_platform
)
from utils import format_file_size, clear_temp_directory, TEMP_DIR
import utils

# Function to parse duration strings like "2:24" to seconds
def parse_duration_to_seconds(duration_str):
    """Convert duration string (like '2:24' or '1:30:45') to seconds."""
    if not duration_str:
        return None
        
    try:
        # If it's already a number, return it
        if isinstance(duration_str, (int, float)):
            return int(duration_str)
            
        # If it's a string that's just a number, convert directly
        if duration_str.isdigit():
            return int(duration_str)
            
        # Handle MM:SS format
        if ':' in duration_str:
            parts = duration_str.split(':')
            
            # Handle HH:MM:SS format
            if len(parts) == 3:
                hours, minutes, seconds = map(int, parts)
                return hours * 3600 + minutes * 60 + seconds
                
            # Handle MM:SS format
            elif len(parts) == 2:
                minutes, seconds = map(int, parts)
                return minutes * 60 + seconds
                
        # If we can't parse it, log and return None
        logger.warning(f"Could not parse duration string: {duration_str}")
        return None
    except Exception as e:
        logger.error(f"Error parsing duration string '{duration_str}': {str(e)}")
        return None

# Set up logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.WARNING  # Тільки попередження та помилки
)
logger = logging.getLogger(__name__)

async def handle_callback_query(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    
    if query.data == "music_recognition":
        await music_recognition_menu(update, context)
    elif query.data.startswith("recognize_"):
        await handle_music_recognition(update, context)

async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle audio files sent by the user."""
    file_path = None
    try:
        # Ensure temp directory exists
        os.makedirs(TEMP_DIR, exist_ok=True)
        
        # Get the audio file
        file = await update.message.audio.get_file()
        file_path = os.path.join(TEMP_DIR, f"audio_{update.message.message_id}.mp3")
        await file.download_to_drive(file_path)
        
        # Check if we're in recognition mode
        recognition_platform = context.user_data.get('recognition_platform')
        if recognition_platform:
            # Remove recognition platform from context
            del context.user_data['recognition_platform']
            
            # Process recognition based on selected platform
            if recognition_platform == 'shazam':
                await recognize_with_shazam(update, file_path)
            elif recognition_platform == 'audD':
                await recognize_with_audD(update, file_path)
            else:
                await update.message.reply_text("❌ Непідтримувана платформа розпізнавання.")
            
            return
        
        # If not in recognition mode, process as regular audio
        await update.message.reply_text("🎵 Обробляю аудіофайл...")
        
        # Process audio (add your audio processing logic here)
        await update.message.reply_text("✅ Аудіофайл оброблено!")
        
    except Exception as e:
        logger.error(f"Error handling audio: {str(e)}", exc_info=True)
        await update.message.reply_text(f"❌ Помилка: {str(e)}")
    finally:
        # Clean up temporary files
        if file_path and os.path.exists(file_path):
            try:
                from utils import cleanup_temp_files
                cleanup_temp_files(file_path)
            except Exception as e:
                logger.error(f"Error cleaning up temporary files: {str(e)}", exc_info=True)
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /start command."""
    user = update.effective_user
    
    # Send welcome message with supported platforms
    message = "🎶 Вітаю! Я можу допомогти вам завантажити музику з різних платформ.\n\n"
    message += "Підтримувані платформи:\n"
    message += "• YouTube\n"
    message += "• SoundCloud\n"
    message += "• Spotify\n"
    message += "• TikTok\n"
    message += "\n"
    message += "Просто відправте мені посилання на трек або використайте команди:\n"
    message += "/start - показати це повідомлення\n"
    message += "/help - отримати допомогу\n"
    message += "/recognize - розпізнати музику"
    
    await update.message.reply_text(message)

async def recognize_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /recognize command."""
    await update.message.reply_text(
        "🎶 Виберіть платформу для розпізнавання музики:",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton("Shazam", callback_data='recognize_shazam'),
                InlineKeyboardButton("audD", callback_data='recognize_audD')
            ]
        ])
    )
    
    keyboard = [
        [InlineKeyboardButton("Підтримка YouTube", callback_data="info_youtube")],
        [InlineKeyboardButton("Підтримка SoundCloud", callback_data="info_soundcloud")],
        [InlineKeyboardButton("Підтримка Spotify", callback_data="info_spotify")],
        [InlineKeyboardButton("Підтримка TikTok", callback_data="info_tiktok")],
        [InlineKeyboardButton("Розпізнавання музики", callback_data="music_recognition")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_message, reply_markup=reply_markup)

async def music_recognition_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show music recognition platform selection menu."""
    keyboard = [
        [InlineKeyboardButton("Shazam", callback_data="recognize_shazam")],
        [InlineKeyboardButton("audD", callback_data="recognize_audd")],
        [InlineKeyboardButton("Обидва", callback_data="recognize_both")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        "Виберіть платформу для розпізнавання музики:",
        reply_markup=reply_markup
    )

async def handle_music_recognition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle music recognition based on user's choice."""
    query = update.callback_query
    await query.answer()
    
    # Get the audio file from context
    audio_file = context.user_data.get('audio_file')
    if not audio_file or not os.path.exists(audio_file):
        await query.message.reply_text("❌ Файл для розпізнавання не знайдено. Будь ласка, спробуйте ще раз.")
        return
    
    try:
        # Choose recognition method based on user's choice
        if query.data == "recognize_shazam":
            result = await recognize_with_shazam(audio_file)
        elif query.data == "recognize_audd":
            result = await recognize_with_audD(audio_file)  # Fixed function name (audd -> audD)
        else:
            # If neither Shazam nor AudD was selected, try both
            result = await recognize_with_shazam(audio_file) or await recognize_with_audD(audio_file)
        
        if result and 'title' in result and 'artist' in result:
            message = f"🎵 Знайдено пісню!\n\n"
            message += f"Назва: {result['title']}\n"
            message += f"Виконавець: {result['artist']}\n"
            if 'confidence' in result:
                message += f"Довірчість: {result['confidence']:.2f}\n"
            
            await query.message.reply_text(message)
        else:
            await query.message.reply_text("❌ Не вдалося розпізнати пісню. Спробуйте іншу платформу або інший файл.")
            
    except Exception as e:
        logger.error(f"Error in music recognition: {str(e)}", exc_info=True)
        await query.message.reply_text("❌ Виникла помилка при розпізнаванні музики. Спробуйте ще раз.")
    finally:
        # Clean up the temporary file
        if audio_file and os.path.exists(audio_file):
            try:
                from utils import cleanup_temp_files
                cleanup_temp_files(audio_file)
                if 'audio_file' in context.user_data:
                    del context.user_data['audio_file']
            except Exception as e:
                logger.error(f"Error cleaning up temporary files: {str(e)}", exc_info=True)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a help message."""
    await update.message.reply_text(
        "🎵 Надішліть посилання на:\n"
        "• YouTube\n"
        "• SoundCloud\n"
        "• Spotify\n"
        "• TikTok\n\n"
        "@phasegym_bot"
    )

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send information about the bot."""
    about_text = (
        "🎵 Music Bot\n\n"
        "Цей бот допомагає завантажувати музику з різних платформ:\n"
        "- YouTube ✅\n"
        "- SoundCloud ✅\n"
        f"- Spotify {spotify_status}\n\n"
        "Просто надішліть посилання, і я конвертую його в аудіофайл для вас!\n\n"
        "⚙️ Працює на python-telegram-bot та yt-dlp\n"
        "📊 Введіть /stats для перегляду вашої статистики"
        "\n\n@phasegym_bot"
    )
    
    await update.message.reply_text(about_text)

# Stats command removed to save memory

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button callbacks from inline keyboards."""
    query = update.callback_query
    await query.answer()
    
    if query.data == "info_youtube":
        info_text = (
            "🎥 Інформація про підтримку YouTube:\n\n"
            "✅ Звичайні відео з YouTube\n"
            "✅ Посилання YouTube Music\n"
            "✅ YouTube Shorts\n"
            "✅ YouTube плейлисти (тільки перша пісня)\n\n"
            "Просто вставте будь-яке посилання на YouTube, і я витягну аудіо для вас!"
            "\n\n@phasegym_bot"
        )
    elif query.data == "info_soundcloud":
        info_text = (
            "🔊 Інформація про підтримку SoundCloud:\n\n"
            "✅ Звичайні треки SoundCloud\n"
            "✅ Сети SoundCloud (тільки перший трек)\n\n"
            "Просто вставте будь-яке посилання на SoundCloud, і я завантажу його для вас!"
            "\n\n@phasegym_bot"
        )
    elif query.data == "info_spotify":
        # Перевіряємо статус Spotify
        from downloader import check_spotify_status
        spotify_status = "✅ Активно" if check_spotify_status() else "❌ Тимчасово недоступно"
        
        info_text = (
            f"🟢 Інформація про підтримку Spotify: {spotify_status}\n\n"
            "✅ Треки Spotify\n"
            "✅ Альбоми Spotify (тільки перший трек)\n"
            "✅ Плейлисти Spotify (тільки перший трек)\n\n"
        )
        
        if check_spotify_status():
            info_text += "Просто вставте будь-яке посилання на Spotify, і я знайду та завантажу його для вас!"
        else:
            info_text += "⚠️ Завантаження зі Spotify тимчасово недоступне через технічні проблеми. Будь ласка, спробуйте пізніше або використовуйте YouTube чи SoundCloud."
            
        info_text += "\n\n@phasegym_bot"
    else:
        info_text = "Вибрано невідому опцію"
    
    await query.edit_message_text(text=info_text)

async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle URLs sent by the user."""
    url = update.message.text.strip()
    processing_message = None
    status_msg = None
    audio_file = None
    platform = None
    
    try:
        # Validate URL
        if not is_valid_url(url):
            await update.message.reply_text(ERROR_MESSAGES["invalid_url"])
            return
        
        # Detect platform
        platform = detect_platform(url)
        if not platform:
            await update.message.reply_text(ERROR_MESSAGES["unsupported_platform"])
            return
        
        # Send initial processing message
        processing_message = await update.message.reply_text(
            f"🔄 Обробляю ваше посилання на {platform}. Це може зайняти деякий час..."
        )
        
        # Ensure temp directory exists
        os.makedirs(TEMP_DIR, exist_ok=True)
        
        # Processing based on platform
        if platform == "youtube":
            status_msg = await update.message.reply_text("📥 Завантажую з YouTube...")
            audio_file, title, artist, duration = await download_from_youtube(url)
        elif platform == "soundcloud":
            status_msg = await update.message.reply_text("📥 Завантажую з SoundCloud...")
            audio_file, title, artist, duration = await download_from_soundcloud(url)
        elif platform == "spotify":
            if not check_spotify_status():
                await processing_message.edit_text(
                    "❌ Наразі завантаження зі Spotify тимчасово недоступне. "
                    "Будь ласка, спробуйте посилання з YouTube або SoundCloud.\n\n@phasegym_bot"
                )
                logger.error("Spotify downloads unavailable - client not initialized or invalid")
                return
                
            status_msg = await update.message.reply_text("📥 Завантажую з Spotify...")
            audio_file, title, artist, duration = await download_from_spotify(url)
        elif platform == "tiktok":
            try:
                # Initialize variables
                title = "TikTok Audio"
                artist = "Unknown Artist"
                duration = None
                
                # Single status message that we'll update
                status_msg = await processing_message.edit_text("🔍 Шукаю та завантажую трек з TikTok...")
                
                # Download the TikTok audio
                audio_file = await download_from_tiktok(url)
                
                if not audio_file or not os.path.exists(audio_file):
                    await processing_message.edit_text("❌ Не вдалося завантажити аудіо з TikTok. Спробуйте ще раз.")
                    return
                    
                # Try to recognize the music without additional messages
                recognition_result = await recognize_music(update, audio_file, silent=True)
                
                if recognition_result and 'track' in recognition_result and recognition_result['track']:
                    track = recognition_result['track']
                    title = track.get('title', 'Невідомий трек')
                    artist = track.get('subtitle', track.get('artist', 'Невідомий виконавець'))
                    
                    # Always try to find the full track on SoundCloud for TikTok videos
                    # since TikTok usually contains only short clips
                    await status_msg.edit_text(f'🔍 Розпізнано: {artist} - {title}. Шукаю повну версію...')
                    
                    # Try multiple search queries to find the best match
                    search_queries = [
                        f'{artist} {title}',
                        f'{title} {artist}',
                        f'{artist} - {title}',
                        title  # Sometimes just the title works better
                    ]
                    
                    search_results = None
                    for search_query in search_queries:
                        search_results = await search_soundcloud(search_query)
                        if search_results and len(search_results) > 0:
                            break
                    
                    if search_results:
                        # Filter results to find the best match (avoid previews and short tracks)
                        best_track = None
                        for sc_track in search_results[:5]:  # Check first 5 results
                            track_title = sc_track.get('title', '').lower()
                            # Skip tracks that are likely previews or short versions
                            if any(keyword in track_title for keyword in ['preview', 'snippet', 'teaser', '15 sec', '30 sec', 'clip', 'sample']):
                                continue
                            # Prefer tracks with longer duration info if available
                            duration_info = sc_track.get('duration', 0)
                            if duration_info and duration_info > 120:  # Prefer tracks longer than 2 minutes
                                best_track = sc_track
                                break
                            elif not best_track and duration_info > 60:  # At least 1 minute as fallback
                                best_track = sc_track
                        
                        if not best_track:
                            # If no good match found, try the first result anyway
                            best_track = search_results[0]
                        
                        sc_url = best_track['url']
                        
                        # Try multiple tracks from search results if first one fails
                        download_successful = False
                        for attempt_track in search_results[:3]:  # Try first 3 results
                            try:
                                sc_url = attempt_track['url']
                                logger.info(f"Trying to download: {attempt_track.get('title', 'Unknown')} from {sc_url}")
                                
                                # Check if this is a YouTube result (fallback)
                                if attempt_track.get('platform') == 'youtube':
                                    # Download from YouTube instead
                                    sc_audio_file, sc_title, sc_artist, sc_duration = await download_from_youtube(sc_url)
                                else:
                                    # Download the full track from SoundCloud
                                    sc_audio_file, sc_title, sc_artist, sc_duration = await download_from_soundcloud(sc_url)
                                
                                if sc_audio_file and os.path.exists(sc_audio_file):
                                    download_successful = True
                                    best_track = attempt_track  # Update best_track to the successful one
                                    break
                                    
                            except Exception as download_error:
                                logger.error(f"Failed to download track {attempt_track.get('title', 'Unknown')}: {str(download_error)}")
                                continue
                        
                        if not download_successful:
                            raise Exception("Failed to download any tracks from search results")
                        
                        # File already verified in the download loop above
                        try:
                            # Get duration of SoundCloud track to verify it's longer
                            try:
                                result = subprocess.run([
                                    'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
                                    '-of', 'csv=p=0', sc_audio_file
                                ], capture_output=True, text=True)
                                
                                if result.returncode == 0 and result.stdout.strip():
                                    sc_duration_seconds = float(result.stdout.strip())
                                    
                                    # If SoundCloud version is longer than 30 seconds, use it
                                    if sc_duration_seconds > 30:
                                        # Delete the temporary TikTok audio file
                                        try:
                                            if os.path.exists(audio_file):
                                                cleanup_temp_files(audio_file)
                                        except Exception as e:
                                            logger.error(f"Error cleaning up TikTok audio file: {str(e)}")
                                        
                                        audio_file = sc_audio_file
                                        title = sc_title or title
                                        artist = sc_artist or artist
                                        duration = sc_duration
                                        source = "YouTube" if best_track.get('platform') == 'youtube' else "SoundCloud"
                                        await status_msg.edit_text(f'✅ Знайдено повну версію на {source}: {artist} - {title} ({duration})')
                                    else:
                                        # SoundCloud version is also short, keep TikTok version
                                        try:
                                            if os.path.exists(sc_audio_file):
                                                cleanup_temp_files(sc_audio_file)
                                        except Exception as e:
                                            logger.error(f"Error cleaning up SoundCloud audio file: {str(e)}")
                                        
                                        await status_msg.edit_text(f'⚠️ Знайдена версія також коротка. Використовую TikTok аудіо: {artist} - {title}')
                                else:
                                    # Can't get duration, use SoundCloud version anyway
                                    try:
                                        if os.path.exists(audio_file):
                                            cleanup_temp_files(audio_file)
                                    except Exception as e:
                                        logger.error(f"Error cleaning up TikTok audio file: {str(e)}")
                                    
                                    audio_file = sc_audio_file
                                    title = sc_title or title
                                    artist = sc_artist or artist
                                    duration = sc_duration
                                    source = "YouTube" if best_track.get('platform') == 'youtube' else "SoundCloud"
                                    await status_msg.edit_text(f'✅ Знайдено трек на {source}: {artist} - {title}')
                                    
                            except Exception as e:
                                logger.error(f"Error checking SoundCloud duration: {str(e)}")
                                # Use SoundCloud version as fallback
                                try:
                                    if os.path.exists(audio_file):
                                        cleanup_temp_files(audio_file)
                                except Exception as cleanup_e:
                                    logger.error(f"Error cleaning up TikTok audio file: {str(cleanup_e)}")
                                
                                audio_file = sc_audio_file
                                title = sc_title or title
                                artist = sc_artist or artist
                                duration = sc_duration
                                source = "YouTube" if best_track.get('platform') == 'youtube' else "SoundCloud"
                                await status_msg.edit_text(f'✅ Знайдено трек на {source}: {artist} - {title}')
                                
                        except Exception as e:
                            logger.error(f"Error downloading from SoundCloud: {str(e)}")
                            await status_msg.edit_text(f'⚠️ Помилка завантаження повної версії. Використовую TikTok аудіо: {artist} - {title}')
                    else:
                        # If we can't find on SoundCloud, just use the TikTok audio
                        await status_msg.edit_text(f'⚠️ Повна версія не знайдена. Використовую TikTok аудіо: {artist} - {title}')
                else:
                    # If recognition fails, just send the TikTok audio as is
                    title = "TikTok Audio"
                    artist = "Unknown Artist"
                    duration = None
                    await status_msg.edit_text("✅ Аудіо з TikTok готове до відправки")
            except Exception as e:
                logger.error(f"Error processing TikTok URL: {str(e)}", exc_info=True)
                if processing_message:
                    await processing_message.edit_text("❌ Сталася помилка при обробці TikTok відео. Спробуйте ще раз.")
                return
        else:
            await processing_message.edit_text(ERROR_MESSAGES["unsupported_platform"] + "\n\n@phasegym_bot")
            return
        
        # Delete status message if it exists
        if status_msg and platform != "tiktok":  # For TikTok, we'll delete the status message later
            try:
                await status_msg.delete()
            except Exception as e:
                logger.warning(f"Could not delete status message: {str(e)}")
        
        # Validate downloaded file
        if not audio_file or not os.path.exists(audio_file):
            error_msg = ERROR_MESSAGES["download_failed"]
            if platform == "tiktok":
                error_msg = "❌ Не вдалося завантажити аудіо з TikTok. Спробуйте ще раз."
            await processing_message.edit_text(error_msg + "\n\n@phasegym_bot")
            return
        
        # Get file size and format it
        try:
            file_size = os.path.getsize(audio_file)
            size_str = format_file_size(file_size)
            
            # Update processing message
            await processing_message.edit_text(f"✅ Завантаження завершено! Надсилаю файл ({size_str})...")
            
            # Prepare caption
            caption = f"🎵 {title}\n"
            if artist and artist != "Unknown Artist":
                caption += f"👤 {artist}\n"
            if duration:
                caption += f"⏱️ Тривалість: {duration}\n"
            caption += f"🔗 Джерело: {platform.capitalize()}\n"
            
            # Add sender info for specific users
            user_id = update.effective_user.id
            sender_names = {
                926879720: "назар",
                2051075069: "микола", 
                5960073246: "влад"
            }
            
            if user_id in sender_names:
                caption += f"🩸Sent by {sender_names[user_id]}🩸\n"
            
            caption += "\n@phasegym_bot"
            
            # Send the audio file with timeout handling
            try:
                with open(audio_file, 'rb') as audio:
                    # Prepare thumbnail if exists
                    thumbnail = None
                    try:
                        thumbnail_path = os.path.join(os.path.dirname(__file__), 'assets', 'cover.jpg')
                        if os.path.exists(thumbnail_path):
                            with open(thumbnail_path, 'rb') as thumb_file:
                                thumbnail = thumb_file.read()
                                logger.info(f"Thumbnail loaded: {len(thumbnail)} bytes")
                    except Exception as e:
                        logger.warning(f"Could not load thumbnail: {str(e)}")
                        thumbnail = None
                    
                    # Set a longer timeout for sending large files (120 seconds)
                    await asyncio.wait_for(
                        update.message.reply_audio(
                            audio=audio,
                            title=title[:64],  # Telegram has a 64-character limit for titles
                            performer=artist[:64] if artist else "Unknown Artist",
                            caption=caption[:1024],  # Telegram caption limit is 1024 characters
                            duration=parse_duration_to_seconds(duration) if duration else None,
                            thumbnail=thumbnail if thumbnail else None
                        ),
                        timeout=120  # 2 minutes timeout
                    )
            except asyncio.TimeoutError:
                logger.error(f"Timeout while sending audio file: {audio_file}")
                await processing_message.edit_text("❌ Час очікування перевищено при відправці файлу. Можливо, файл занадто великий або є проблеми з мережею.\n\n@phasegym_bot")
                return
            
            # Statistics disabled to save memory
            pass
            
            # Delete processing message
            try:
                await processing_message.delete()
            except Exception as e:
                logger.warning(f"Could not delete processing message: {str(e)}")
                
        except Exception as e:
            logger.error(f"Error preparing file for sending: {str(e)}")
            await processing_message.edit_text(
                f"❌ Помилка при підготовці файлу: {str(e)}\n\n@phasegym_bot"
            )
            
    except Exception as e:
        logger.error(f"Error downloading from {platform if platform else 'unknown'}: {str(e)}", exc_info=True)
        error_message = (
            f"❌ Помилка: {str(e)}\n\n"
            "Будь ласка, спробуйте інше посилання або зверніться пізніше.\n\n"
            "@phasegym_bot"
        )
        if processing_message:
            await processing_message.edit_text(error_message)
        else:
            await update.message.reply_text(error_message)
    
    finally:
        # Clean up temporary files
        if 'audio_file' in locals() and audio_file and isinstance(audio_file, str):
            try:
                if os.path.exists(audio_file):
                    logger.debug(f"Cleaning up temporary file: {audio_file}")
                    from utils import cleanup_temp_files
                    cleanup_temp_files(audio_file)
                    logger.debug(f"Successfully cleaned up temporary file: {audio_file}")
                else:
                    logger.warning(f"Temporary file does not exist, skipping cleanup: {audio_file}")
            except Exception as e:
                logger.error(f"Error cleaning up temporary files: {str(e)}", exc_info=True)

async def search_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the /search command to search for tracks on SoundCloud."""
    if not context.args:
        await update.message.reply_text(
            "Будь ласка, вкажіть назву треку для пошуку.\n"
            "Наприклад: /search <назва треку>"
        )
        return

    query = ' '.join(context.args)
    processing_message = await update.message.reply_text(f'🔍 Шукаю "{query}" на SoundCloud...')
    
    try:
        # Search for tracks
        results = await search_soundcloud(query)
        
        if not results:
            await processing_message.edit_text(
                f'❌ Не вдалося знайти треки за запитом "{query}".\n'
                'Спробуйте інший запит або переконайтеся, що назва вірна.'
            )
            return
            
        # Create a list of search results
        message = f'🔍 Результати пошуку для "{query}":\n\n'
        keyboard = []
        
        for i, track in enumerate(results[:5], 1):
            message += (
                f"{i}. {track.get('title', 'Невідомий трек')} - {track.get('artist', 'Невідомий виконавець')}\n"
                f"   🕒 {track.get('duration', '0:00')}\n\n"
            )
            track_title = track.get('title', 'Невідомий трек')
            keyboard.append([
                InlineKeyboardButton(
                    f"{i}. {track_title[:30]}{'...' if len(track_title) > 30 else ''}",
                    callback_data=f"download_sc:{track.get('url', '')}"
                )
            ])
            
        message += "\nОберіть трек для завантаження:"
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        await processing_message.edit_text(message, reply_markup=reply_markup)
        
    except Exception as e:
        logger.error(f"Error in search_command: {str(e)}", exc_info=True)
        await processing_message.edit_text(
            "❌ Сталася помилка під час пошуку. Будь ласка, спробуйте ще раз пізніше."
        )

async def handle_download_sc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle the callback for downloading a SoundCloud track."""
    query = update.callback_query
    await query.answer()
    
    # Extract URL from callback data
    url = query.data.split(':', 1)[1] if ':' in query.data else ''
    if not url:
        await query.message.reply_text("❌ Помилка: не вдалося отримати посилання на трек.")
        return
        
    processing_message = await query.message.reply_text("⬇️ Завантажую аудіо...")
    
    try:
        # Download the track
        audio_file, title, artist, duration = await download_from_soundcloud(url)
        file_size = os.path.getsize(audio_file) / (1024 * 1024)  # Size in MB
        
        if file_size > 50:  # Telegram's file size limit is 50MB
            await processing_message.edit_text(
                f"❌ Файл занадто великий ({file_size:.1f}MB). "
                "Максимальний розмір файлу - 50MB."
            )
            return
            
        # Prepare caption with sender info for specific users
        caption = f"🎵 {title}\n"
        if artist and artist != "Unknown Artist":
            caption += f"👤 {artist}\n"
        if duration:
            caption += f"⏱️ Тривалість: {duration}\n"
        caption += f"🔗 Джерело: SoundCloud\n"
        
        # Add sender info for specific users
        user_id = query.from_user.id
        sender_names = {
            926879720: "wählen",
            2051075069: "DX", 
            5960073246: "klappy"
        }
        
        if user_id in sender_names:
            caption += f"🩸Sent by {sender_names[user_id]}🩸\n"
        
        caption += "\n@phasegym_bot"
        
        # Send the audio file with timeout handling
        try:
            with open(audio_file, 'rb') as audio:
                # Prepare thumbnail if exists
                thumbnail = None
                try:
                    thumbnail_path = os.path.join(os.path.dirname(__file__), 'assets', 'cover.jpg')
                    if os.path.exists(thumbnail_path):
                        with open(thumbnail_path, 'rb') as thumb_file:
                            thumbnail = thumb_file.read()
                            logger.info(f"Thumbnail loaded: {len(thumbnail)} bytes")
                except Exception as e:
                    logger.warning(f"Could not load thumbnail: {str(e)}")
                    thumbnail = None
                
                # Set a longer timeout for sending large files (120 seconds)
                await asyncio.wait_for(
                    context.bot.send_audio(
                        chat_id=query.message.chat_id,
                        audio=audio,
                        title=title,
                        performer=artist,
                        caption=caption[:1024],  # Telegram caption limit is 1024 characters
                        duration=parse_duration_to_seconds(duration),
                        reply_to_message_id=query.message.message_id,
                        thumbnail=thumbnail if thumbnail else None
                    ),
                    timeout=120  # 2 minutes timeout
                )
        except asyncio.TimeoutError:
            logger.error(f"Timeout while sending audio file: {audio_file}")
            await processing_message.edit_text("❌ Час очікування перевищено при відправці файлу. Можливо, файл занадто великий або є проблеми з мережею.")
            return
            
        await processing_message.delete()
        
    except Exception as e:
        logger.error(f"Error in handle_download_sc: {str(e)}", exc_info=True)
        await processing_message.edit_text(
            "❌ Не вдалося завантажити аудіо. Будь ласка, спробуйте ще раз пізніше."
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle non-command messages."""
    # Check if the message is a reply to the bot's message with a button
    if update.message.reply_to_message and update.message.reply_to_message.from_user.is_bot:
        # This is a reply to the bot's message, likely an answer to a question
        await handle_music_recognition(update, context)
    # Check if the message contains a URL
    elif update.message.text and any(link in update.message.text.lower() for link in ['http://', 'https://', 'www.']):
        await handle_url(update, context)
    else:
        # For any other text message, show the help message
        await help_command(update, context)

async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log errors caused by updates."""
    logger.error(f"Update {update} caused error: {context.error}")
    
    # Notify user
    if update.effective_message:
        await update.effective_message.reply_text(
            "❌ Сталася помилка під час обробки вашого запиту. Будь ласка, спробуйте пізніше."
            "\n\n@phasegym_bot"
        )

def setup_bot():
    """Setup the bot application."""
    try:
        # Create application
        application = Application.builder().token(TELEGRAM_TOKEN).build()
        
        # Add command handlers
        application.add_handler(CommandHandler("start", start_command))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("about", about_command))
        # Stats and recognize commands removed to save memory
        application.add_handler(CommandHandler("search", search_command))
        
        # Add message handlers
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
        application.add_handler(MessageHandler(filters.AUDIO, handle_audio))
        
        # Add callback query handlers
        application.add_handler(CallbackQueryHandler(button_callback, pattern=r'^recognize_'))
        application.add_handler(CallbackQueryHandler(handle_download_sc, pattern=r'^download_sc:'))
        
        # Add error handler
        application.add_error_handler(error_handler)
        
        return application
        
    except Exception as e:
        logger.error(f"Error setting up bot: {str(e)}", exc_info=True)
        raise

async def main():
    """Run the bot."""
    application = None
    try:
        # Setup the bot
        application = setup_bot()
        
        # Run the bot until the user presses Ctrl-C
        await application.initialize()
        await application.start()
        await application.updater.start_polling(allowed_updates=Update.ALL_TYPES)
        await application.bot.get_me()  # Test the bot connection
        
        # Keep the application running until interrupted
        while True:
            await asyncio.sleep(3600)  # Sleep for 1 hour and repeat
            
    except asyncio.CancelledError:
        pass  # Ignore cancellation during shutdown
    except Exception as e:
        logger.error(f"Error running bot: {str(e)}")
        raise
    finally:
        if application and application.running:
            await application.stop()
            await application.shutdown()
