import os
import re
import uuid
import logging
import asyncio
import time
import random
from urllib.parse import urlparse, urlencode
from config import (
    SPOTIFY_CLIENT_ID, 
    SPOTIFY_CLIENT_SECRET, 
    MAX_TELEGRAM_FILE_SIZE, 
    MAX_DURATION_MINUTES,
    TEMP_DIR,
    ERROR_MESSAGES,
    SHAZAM_API_KEY,
    AUDD_API_KEY
)
from utils import cleanup_temp_files, format_file_size

# Lazy imports - завантажуємо тільки коли потрібно
# import yt_dlp - буде імпортовано в функціях
# import spotipy - буде імпортовано в функціях
# import aiohttp - буде імпортовано в функціях
# import requests - буде імпортовано в функціях

# ... existing code ...
# ... existing code ...
# Auto-detect ffmpeg paths for local development and hosting
import shutil
import platform

def get_ffmpeg_paths():
    """Auto-detect ffmpeg and ffprobe paths for different environments."""
    
    # Hosting paths (your server) - Linux
    hosting_ffmpeg = '/var/www/user67146/data/bin/ffmpeg'
    hosting_ffprobe = '/var/www/user67146/data/bin/ffprobe'
    
    # Check if we're on hosting (if hosting paths exist)
    if os.path.exists(hosting_ffmpeg) and os.path.exists(hosting_ffprobe):
        print("Using hosting ffmpeg paths")
        return hosting_ffmpeg, hosting_ffprobe
    
    # Try to find ffmpeg in system PATH (most common on Linux)
    ffmpeg_path = shutil.which('ffmpeg')
    ffprobe_path = shutil.which('ffprobe')
    
    if ffmpeg_path and ffprobe_path:
        print(f"Found ffmpeg in system PATH: {ffmpeg_path}")
        return ffmpeg_path, ffprobe_path
    
    # Linux common paths
    common_linux_paths = [
        '/usr/bin/ffmpeg',
        '/usr/local/bin/ffmpeg',
        '/snap/bin/ffmpeg',  # Ubuntu snap
        '/opt/ffmpeg/bin/ffmpeg',
        '/home/user/bin/ffmpeg',
    ]
    
    for path in common_linux_paths:
        if os.path.exists(path):
            ffprobe_path = path.replace('ffmpeg', 'ffprobe')
            if os.path.exists(ffprobe_path):
                print(f"Found ffmpeg on Linux: {path}")
                return path, ffprobe_path
    
    # If nothing found, return None and let yt-dlp handle it
    print("FFmpeg not found in common locations. yt-dlp will try to find it automatically.")
    return None, None

# Set up ffmpeg paths
FFMPEG_PATH, FFPROBE_PATH = get_ffmpeg_paths()

# Configure yt-dlp to use the correct FFmpeg path
yt_dlp_config = {
    'ffmpeg_location': FFMPEG_PATH,
    'prefer_ffmpeg': True,
}
# ... existing code ...

# ... existing code ...
# Ensure temp directory exists
def create_temp_dir():
    """Create the temporary directory if it doesn't exist."""
    try:
        # Get absolute path to temp directory
        abs_temp_dir = os.path.abspath(TEMP_DIR)
        
        # Create directory with full permissions
        if not os.path.exists(abs_temp_dir):
            os.makedirs(abs_temp_dir, exist_ok=True)
            logger.info(f"Created temporary directory: {abs_temp_dir}")
            
        # Check if directory is writable
        test_file = os.path.join(abs_temp_dir, 'test.txt')
        try:
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            logger.info(f"Successfully tested write access to {abs_temp_dir}")
        except Exception as e:
            logger.error(f"Cannot write to temp directory: {str(e)}")
            raise Exception(f"Cannot write to temp directory: {str(e)}")
            
        return abs_temp_dir
        
    except Exception as e:
        logger.error(f"Failed to create temp directory: {str(e)}")
        raise Exception(f"Failed to create temp directory: {str(e)}")

# Set up logging
logger = logging.getLogger(__name__)

# Configure yt-dlp to use our ffmpeg (only if ffmpeg is found)
def get_base_ydl_opts():
    """Get base yt-dlp options with ffmpeg paths if available."""
    base_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False
    }
    
    # Only add ffmpeg paths if they are found
    if FFMPEG_PATH:
        base_opts['ffmpeg_location'] = FFMPEG_PATH
        base_opts['prefer_ffmpeg'] = True
        # Use logger if available, otherwise print
        try:
            logger.info(f"Using ffmpeg at: {FFMPEG_PATH}")
        except NameError:
            print(f"Using ffmpeg at: {FFMPEG_PATH}")
    else:
        try:
            logger.warning("FFmpeg not found, yt-dlp will try to find it automatically")
        except NameError:
            print("FFmpeg not found, yt-dlp will try to find it automatically")
    
    if FFPROBE_PATH:
        base_opts['ffprobe_location'] = FFPROBE_PATH
    
    return base_opts


# Apply yt-dlp configuration globally
yt_dlp.utils.std_headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                  'AppleWebKit/537.36 (KHTML, like Gecko) '
                  'Chrome/91.0.4472.124 Safari/537.36'
}
# Set up logging
logger = logging.getLogger(__name__)

async def recognize_with_shazam(update, file_path, silent=False):
    """Recognize music using Shazam API with the updated endpoint."""
    try:
        # Send processing message if not in silent mode
        if update and update.message and not silent:
            try:
                await update.message.reply_text("🔍 Розпізнаю музику через Shazam...")
            except Exception as e:
                logger.error(f"Error sending message: {str(e)}")
        
        logger.info(f"Starting Shazam recognition for file: {file_path}")
        
        # Check if file exists and is not empty
        if not os.path.exists(file_path):
            logger.error(f"Audio file does not exist: {file_path}")
            return None
            
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            logger.error(f"Audio file is empty: {file_path}")
            return None
            
        logger.info(f"Audio file size: {file_size} bytes")
        
        # Prepare headers for the new Shazam API endpoint
        headers = {
            'x-rapidapi-key': SHAZAM_API_KEY,
            'x-rapidapi-host': 'shazam-api6.p.rapidapi.com'
        }
        
        # Prepare the file for upload
        with open(file_path, 'rb') as audio_file:
            files = {'upload_file': (os.path.basename(file_path), audio_file, 'audio/mpeg')}
            
            # Use requests to send the file (aiohttp has issues with file uploads)
            logger.info(f"Sending request to new Shazam API endpoint with audio file")
            
            # Create a synchronous function to use with asyncio.to_thread
            def make_request():
                try:
                    response = requests.post(
                        'https://shazam-api6.p.rapidapi.com/shazam/recognize/',
                        headers=headers,
                        files=files,
                        timeout=30
                    )
                    return response
                except Exception as e:
                    logger.error(f"Request error: {str(e)}")
                    return None
            
            # Run the synchronous request in a thread to avoid blocking
            response = await asyncio.to_thread(make_request)
            
            if not response:
                logger.error("Failed to get response from Shazam API")
                return None
                
            logger.info(f"Shazam API response status: {response.status_code}")
            
            if response.status_code != 200:
                logger.error(f"Shazam API error: {response.status_code} - {response.text}")
                return None
            
            try:
                result = response.json()
                logger.info(f"Shazam API response: {result}")
                
                # Check if track was recognized
                if result and 'track' in result:
                    track_info = result['track']
                    logger.info(f"Shazam recognized track: {track_info.get('title', 'Unknown')} by {track_info.get('subtitle', 'Unknown')}")
                    
                    # Format the result to match the expected structure
                    formatted_result = {
                        'track': {
                            'title': track_info.get('title', 'Unknown'),
                            'subtitle': track_info.get('subtitle', track_info.get('artist', 'Unknown')),
                            'artist': track_info.get('subtitle', track_info.get('artist', 'Unknown'))
                        }
                    }
                    return formatted_result
                elif result and 'matches' in result and result['matches'] and len(result['matches']) > 0:
                    # Get the first match
                    match = result['matches'][0]
                    if 'track' in match:
                        track_info = match['track']
                        formatted_result = {
                            'track': {
                                'title': track_info.get('title', 'Unknown'),
                                'subtitle': track_info.get('subtitle', track_info.get('artist', 'Unknown')),
                                'artist': track_info.get('subtitle', track_info.get('artist', 'Unknown'))
                            }
                        }
                        logger.info(f"Shazam recognized track: {formatted_result['track']['title']} by {formatted_result['track']['subtitle']}")
                        return formatted_result
                
                logger.warning("Shazam API returned a response but no track was found")
                return None
            except Exception as e:
                logger.error(f"Error parsing Shazam API response: {str(e)}")
                return None
                    
    except Exception as e:
        logger.error(f"Error in Shazam recognition: {str(e)}", exc_info=True)
        return None

async def recognize_with_audD(update, file_path, silent=False):
    """Recognize music using audD API with improved handling."""
    wav_path = None
    try:
        # Send processing message if not in silent mode
        if update and update.message and not silent:
            await update.message.reply_text("🔍 Розпізнаю музику через audD...")
        
        logger.info(f"Starting audD recognition for file: {file_path}")
        
        # Check if file exists and is not empty
        if not os.path.exists(file_path):
            logger.error(f"Audio file does not exist: {file_path}")
            return None
            
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            logger.error(f"Audio file is empty: {file_path}")
            return None
            
        logger.info(f"Audio file size: {file_size} bytes")
        
        # Convert to WAV for better recognition with audD
        wav_path = file_path.replace('.mp3', '.wav')
        
        # Convert MP3 to WAV using ffmpeg with optimal settings
        if not FFMPEG_PATH:
            logger.error("FFmpeg not found, cannot convert audio for audD recognition")
            return None
            
        process = await asyncio.create_subprocess_exec(
            FFMPEG_PATH,
            '-i', file_path,
            '-acodec', 'pcm_s16le',  # Use PCM format for best quality
            '-ac', '1',              # Mono (works better with recognition)
            '-ar', '16000',          # 16kHz sample rate
            '-q:a', '0',             # Best quality
            wav_path,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            logger.error(f"FFMPEG error: {stderr.decode() if stderr else 'Unknown error'}")
            return None
        
        if not os.path.exists(wav_path) or os.path.getsize(wav_path) == 0:
            logger.error(f"Failed to convert to WAV or WAV file is empty")
            return None
        
        # Use requests for more reliable file uploads
        def make_audd_request():
            try:
                with open(wav_path, 'rb') as f:
                    files = {'file': ('audio.wav', f, 'audio/wav')}
                    data = {
                        'api_token': AUDD_API_KEY,
                        'return': 'spotify,apple_music,deezer,musicbrainz',
                        'accuracy': 'high',
                        'fingerprint': 'true'
                    }
                    response = requests.post(
                        'https://api.audd.io/',
                        files=files,
                        data=data,
                        timeout=30
                    )
                    return response
            except Exception as e:
                logger.error(f"audD request error: {str(e)}")
                return None
        
        # Run the request in a thread to avoid blocking
        logger.info("Sending request to audD API...")
        response = await asyncio.to_thread(make_audd_request)
        
        # Clean up WAV file as soon as we're done with it
        if os.path.exists(wav_path):
            try:
                os.remove(wav_path)
                wav_path = None  # Set to None so we don't try to delete it again in finally
            except Exception as e:
                logger.error(f"Error removing WAV file: {str(e)}")
        
        if not response:
            logger.error("Failed to get response from audD API")
            return None
            
        logger.info(f"audD API response status: {response.status_code}")
        
        if response.status_code != 200:
            logger.error(f"audD API error: {response.status_code} - {response.text}")
            return None
        
        try:
            result = response.json()
            logger.info(f"audD API response: {result}")
            
            if result.get('status') == 'success' and result.get('result'):
                track_info = result['result']
                logger.info(f"audD recognized track: {track_info.get('title', 'Unknown')} by {track_info.get('artist', 'Unknown')}")
                
                # Format the track result to match Shazam format
                formatted_track = {
                    'title': track_info.get('title', 'Unknown'),
                    'subtitle': track_info.get('artist', 'Unknown'),
                    'artist': track_info.get('artist', 'Unknown'),
                    'album': track_info.get('album', ''),
                    'release_date': track_info.get('release_date', ''),
                    'label': track_info.get('label', ''),
                    'apple_music': track_info.get('apple_music', {}),
                    'spotify': track_info.get('spotify', {})
                }
                return {'track': formatted_track}
            else:
                logger.warning("audD API returned a response but no track was found")
                return None
        except Exception as e:
            logger.error(f"Error parsing audD API response: {str(e)}")
            return None
                    
    except Exception as e:
        logger.error(f"Error in audD recognition: {str(e)}", exc_info=True)
        return None
        
    finally:
        # Clean up temporary files
        if wav_path and os.path.exists(wav_path):
            try:
                os.remove(wav_path)
            except Exception as e:
                logger.error(f"Error removing temp file {wav_path}: {str(e)}")

async def recognize_music(update, audio_path, silent=False):
    """Recognize music using both Shazam and audD APIs with enhanced processing."""
    try:
        # Log the audio file details
        file_size = os.path.getsize(audio_path) if os.path.exists(audio_path) else 0
        logger.info(f"Starting music recognition for file: {audio_path} (size: {file_size} bytes)")
        
        if not os.path.exists(audio_path) or file_size == 0:
            logger.error(f"Audio file does not exist or is empty: {audio_path}")
            return None
            
        # Log the attempt to recognize music if not in silent mode
        if update and update.message and not silent:
            await update.message.reply_text("🎵 Аналізую аудіо та шукаю трек... Це може зайняти до 30 секунд.")
        
        # Try direct recognition with the original file first
        logger.info("Trying to recognize with Shazam using the full audio file...")
        shazam_result = await recognize_with_shazam(update, audio_path, silent=silent)
        
        if shazam_result and 'track' in shazam_result and shazam_result['track']:
            logger.info("Shazam recognition successful with full audio file")
            return shazam_result
            
        # If full file failed, try with a segment from the middle of the audio
        logger.info("Full file recognition failed, trying with middle segment...")
        
        # Extract a 15-second segment from the middle of the audio for better recognition
        temp_segment = os.path.join(TEMP_DIR, f"segment_{uuid.uuid4()}.mp3")
        try:
            # Get duration of the audio file
            if not FFMPEG_PATH:
                logger.warning("FFmpeg not found, skipping audio segment extraction")
                return None
                
            process = await asyncio.create_subprocess_exec(
                FFMPEG_PATH, 
                '-i', audio_path, 
                '-hide_banner',
                stdout=asyncio.subprocess.PIPE, 
                stderr=asyncio.subprocess.PIPE
            )
            _, stderr = await process.communicate()
            duration_match = re.search(r'Duration: (\d{2}):(\d{2}):(\d{2})\.(\d{2})', stderr.decode())
            
            if duration_match:
                hours, minutes, seconds, _ = map(int, duration_match.groups())
                total_seconds = hours * 3600 + minutes * 60 + seconds
                
                # Extract 15 seconds from the middle of the track
                start_time = max(0, (total_seconds / 2) - 7.5)  # Start 7.5 seconds before the middle
                
                logger.info(f"Extracting 15-second segment starting at {start_time:.2f}s from audio")
                
                if not FFMPEG_PATH:
                    logger.warning("FFmpeg not found, cannot extract audio segment")
                    return None
                    
                extract_process = await asyncio.create_subprocess_exec(
                    FFMPEG_PATH,
                    '-i', audio_path,
                    '-ss', f"{start_time:.2f}",
                    '-t', '15',
                    '-q:a', '0',
                    '-map', 'a',
                    temp_segment,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await extract_process.communicate()
                
                if os.path.exists(temp_segment) and os.path.getsize(temp_segment) > 0:
                    logger.info(f"Successfully extracted segment to {temp_segment}")
                    # Try recognition with the middle segment
                    shazam_result = await recognize_with_shazam(update, temp_segment, silent=silent)
                    
                    # Clean up temp segment file
                    try:
                        os.remove(temp_segment)
                    except Exception as e:
                        logger.error(f"Error removing temp segment file: {str(e)}")
                    
                    if shazam_result and 'track' in shazam_result and shazam_result['track']:
                        logger.info("Shazam recognition successful with middle segment")
                        return shazam_result
            else:
                logger.warning("Could not determine audio duration")
        except Exception as e:
            logger.error(f"Error extracting audio segment: {str(e)}", exc_info=True)
        
        # If middle segment failed or couldn't be created, try with the beginning of the audio
        logger.info("Middle segment recognition failed, trying beginning segment...")
        beginning_segment = os.path.join(TEMP_DIR, f"beginning_{uuid.uuid4()}.mp3")
        try:
            # Extract first 15 seconds
            if not FFMPEG_PATH:
                logger.warning("FFmpeg not found, cannot extract beginning segment")
                return None
                
            extract_process = await asyncio.create_subprocess_exec(
                FFMPEG_PATH,
                '-i', audio_path,
                '-ss', '0',
                '-t', '15',
                '-q:a', '0',
                '-map', 'a',
                beginning_segment,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await extract_process.communicate()
            
            if os.path.exists(beginning_segment) and os.path.getsize(beginning_segment) > 0:
                shazam_result = await recognize_with_shazam(update, beginning_segment, silent=silent)
                
                # Clean up beginning segment file
                try:
                    os.remove(beginning_segment)
                except Exception as e:
                    logger.error(f"Error removing beginning segment file: {str(e)}")
                
                if shazam_result and 'track' in shazam_result and shazam_result['track']:
                    logger.info("Shazam recognition successful with beginning segment")
                    return shazam_result
        except Exception as e:
            logger.error(f"Error processing beginning segment: {str(e)}")
        finally:
            if os.path.exists(beginning_segment):
                try:
                    os.remove(beginning_segment)
                except Exception as e:
                    logger.error(f"Error removing beginning segment file: {str(e)}")
        
        # If all Shazam attempts failed, try with audD API
        logger.info("Shazam recognition failed, trying with audD API...")
        audd_result = await recognize_with_audD(update, audio_path, silent=silent)
        
        if audd_result and 'track' in audd_result and audd_result['track']:
            logger.info("audD recognition successful")
            return audd_result
            
        # If both APIs failed, return None
        logger.warning("Both Shazam and audD recognition failed")
        if update and update.message and not silent:
            await update.message.reply_text("❌ Не вдалось розпізнати трек. Спробуйте інший аудіофайл або перевірте якість запису.")
        return None
        
    except Exception as e:
        logger.error(f"Error in music recognition: {str(e)}", exc_info=True)
        return None

# Spotify client setup with validation function
spotify_client = None

def initialize_spotify_client():
    """Initialize Spotify client and validate credentials."""
    global spotify_client
    
    if not (SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET):
        logger.warning("Spotify credentials not available. Set SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET.")
        return None
    
    # Для діагностики відображаємо закритий ID (показуємо тільки перші 5 символів)
    logger.info(f"Initializing Spotify client with ID: {SPOTIFY_CLIENT_ID[:5]}...")
    
    try:
        # Крок 1: Створюємо об'єкт SpotifyClientCredentials
        try:
            credentials_manager = SpotifyClientCredentials(
                client_id=SPOTIFY_CLIENT_ID,
                client_secret=SPOTIFY_CLIENT_SECRET
            )
            logger.info("Created SpotifyClientCredentials successfully")
        except Exception as cred_error:
            error_msg = str(cred_error)
            logger.error(f"Error creating SpotifyClientCredentials: {error_msg}")
            if "invalid_client" in error_msg.lower():
                logger.error("Invalid client credentials: Your Client ID or Secret is incorrect.")
            return None
            
        # Крок 2: Створюємо Spotify клієнт
        try:
            client = spotipy.Spotify(client_credentials_manager=credentials_manager)
            logger.info("Created Spotify client successfully")
        except Exception as client_error:
            logger.error(f"Error creating Spotify client: {str(client_error)}")
            return None
        
        # Крок 3: Перевіряємо доступ до API
        try:
            # Виконуємо пошуковий запит для перевірки валідності клієнта
            logger.info("Testing Spotify API access...")
            results = client.search(q="test", limit=1)
            if results and 'tracks' in results and 'items' in results['tracks']:
                logger.info("Spotify API access test succeeded")
            logger.info("Spotify client initialized and validated successfully")
            return client
        except Exception as api_error:
            error_msg = str(api_error)
            logger.error(f"Spotify API access error: {error_msg}")
            
            # Докладна діагностика помилок
            if "unauthorized" in error_msg.lower() or "401" in error_msg:
                logger.error("Unauthorized: Your Spotify credentials are invalid or expired.")
            elif "rate limit" in error_msg.lower() or "429" in error_msg:
                logger.error("Rate limit exceeded: Too many requests to Spotify API.")
            elif "timeout" in error_msg.lower():
                logger.error("Connection timeout: Spotify API is not responding.")
            elif "unexpected status code" in error_msg.lower():
                logger.error(f"Unexpected API response: {error_msg}")
            
            return None
    except Exception as e:
        error_msg = str(e)
        logger.error(f"Spotify client initialization error: {error_msg}")
        # Log specific error types for easier debugging
        if "invalid_client" in error_msg.lower():
            logger.error("Invalid client error: Check your client ID and secret.")
        elif "invalid_grant" in error_msg.lower():
            logger.error("Invalid grant error: Your credentials may have expired.")
        return None

# Функція для перевірки статусу Spotify і реініціалізації клієнта при необхідності
def check_spotify_status():
    """Check Spotify client status and reinitialize if needed."""
    global spotify_client
    
    if not spotify_client:
        logger.info("Spotify client not initialized. Attempting to initialize...")
        spotify_client = initialize_spotify_client()
        
    if spotify_client:
        try:
            # Виконуємо швидкий тест щоб перевірити, чи клієнт все ще валідний
            spotify_client.search(q="test", limit=1)
            logger.info("Spotify client is active and valid")
            return True
        except Exception as e:
            logger.error(f"Spotify client test failed: {str(e)}")
            spotify_client = None
            return False
    return False

def detect_platform(url):
    """Detect which platform the URL belongs to."""
    if not url:
        return None
    
    url = url.strip()
    
    # YouTube
    if 'youtube.com' in url or 'youtu.be' in url:
        return 'youtube'
    
    # SoundCloud
    if 'soundcloud.com' in url:
        return 'soundcloud'
    
    # Spotify
    if 'spotify.com' in url or 'open.spotify.com' in url:
        return 'spotify'
    
    # TikTok
    if 'tiktok.com' in url:
        return 'tiktok'
    
    return None
# Initial client setup
spotify_client = initialize_spotify_client()

def is_valid_url(url):
    """Check if URL is valid and supported."""
    if not url:
        return False
    
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except:
        return False

def detect_platform(url):
    """Detect the platform from the URL."""
    try:
        url = url.lower()
        
        if "youtube.com" in url or "youtu.be" in url or "music.youtube.com" in url:
            return "youtube"
        elif "soundcloud.com" in url:
            return "soundcloud"
        elif "spotify.com" in url or "open.spotify.com" in url:
            return "spotify"
        elif "tiktok.com" in url:
            return "tiktok"
        
        return None
    except Exception as e:
        logger.error(f"Error detecting platform: {str(e)}")
        return None

def format_duration(seconds):
    """Format duration in seconds to MM:SS format."""
    if not seconds:
        return None
    
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"

def safe_file_operation(operation, *args, max_retries=5, **kwargs):
    """
    Execute a file operation with retries to handle file access conflicts.
    
    Args:
        operation: Function to execute (e.g., os.rename, os.remove)
        *args: Arguments to pass to the operation
        max_retries: Maximum number of retry attempts
        **kwargs: Keyword arguments to pass to the operation
        
    Returns:
        Result of the operation if successful
        
    Raises:
        Original exception if all retries fail
    """
    retry_count = 0
    last_exception = None
    
    while retry_count < max_retries:
        try:
            return operation(*args, **kwargs)
        except (PermissionError, OSError) as e:
            # These errors often occur when files are locked by another process
            last_exception = e
            retry_count += 1
            
            if retry_count < max_retries:
                # Add a random delay to avoid synchronization issues
                delay = 0.5 + random.random() * 0.5  # 0.5 to 1.0 seconds
                logger.info(f"File operation failed, retrying in {delay:.2f} seconds (attempt {retry_count}/{max_retries})")
                time.sleep(delay)
            else:
                logger.error(f"File operation failed after {max_retries} attempts: {str(e)}")
                raise
    
    # This should never be reached, but just in case
    if last_exception:
        raise last_exception
    return None

def get_temp_filename(extension="mp3"):
    """Generate a temporary filename."""
    # Add a random component to avoid name conflicts
    random_suffix = str(int(time.time() * 1000) % 10000)  # Last 4 digits of current time in milliseconds
    return os.path.join(TEMP_DIR, f"{uuid.uuid4()}_{random_suffix}.{extension}")

def get_temp_filename_without_extension():
    """Generate a temporary filename without extension (for yt-dlp postprocessors)."""
    # Add a random component to avoid name conflicts
    random_suffix = str(int(time.time() * 1000) % 10000)  # Last 4 digits of current time in milliseconds
    return os.path.join(TEMP_DIR, f"{uuid.uuid4()}_{random_suffix}")

async def find_downloaded_file(temp_file, platform=""):
    """Find the actual downloaded file from yt-dlp output."""
    # Possible file extensions that yt-dlp might create
    possible_files = [
        f"{temp_file}.mp3",
        f"{temp_file}.m4a", 
        f"{temp_file}.webm",
        f"{temp_file}.wav",
        temp_file,  # Sometimes no extension is added
    ]
    
    # First quick check
    for possible_file in possible_files:
        if os.path.exists(possible_file) and os.path.getsize(possible_file) > 0:
            logger.info(f"Found {platform} downloaded file: {possible_file}")
            return possible_file
    
    # If not found immediately, wait and retry
    for attempt in range(5):
        await asyncio.sleep(1)
        logger.info(f"Waiting for {platform} file to be available (attempt {attempt+1}/5)")
        
        for possible_file in possible_files:
            if os.path.exists(possible_file) and os.path.getsize(possible_file) > 0:
                logger.info(f"Found {platform} file after waiting: {possible_file}")
                return possible_file
    
    # If still not found, list directory contents for debugging
    temp_files = []
    try:
        temp_files = os.listdir(TEMP_DIR)
        logger.error(f"Files in temp directory: {temp_files}")
        logger.error(f"Expected files: {possible_files}")
    except Exception as e:
        logger.error(f"Could not list temp directory: {e}")
    
    raise FileNotFoundError(f"{platform} file not found. Expected one of: {possible_files}")

async def download_from_youtube(url):
    """Download audio from YouTube with improved file handling."""
    temp_file = get_temp_filename_without_extension()  # Don't add .mp3 extension here
    
    # Create a custom yt-dlp hook to handle file operations safely
    def my_hook(d):
        if d['status'] == 'finished':
            logger.info(f"Download finished: {d['filename']}")
    
    ydl_opts = get_base_ydl_opts()
    ydl_opts.update({
        'format': '18/worst[height<=360]/bestaudio[ext=m4a]/bestaudio/best',  # Format 18 is most compatible
        'outtmpl': temp_file,
        'noplaylist': True,  # Only download the video, not the playlist
        'quiet': False,
        'no_warnings': False,
        'progress_hooks': [my_hook],
        'ignoreerrors': False,
        'extractaudio': True,
        'audioformat': 'mp3',
        'audioquality': '128',  # Lower quality to avoid restrictions
        'prefer_free_formats': True,
        'youtube_include_dash_manifest': False,  # Disable DASH to avoid format issues
        'extractor_args': {
            'youtube': {
                'skip': ['dash', 'hls'],  # Skip problematic formats
                'player_client': ['android', 'web', 'tv_embedded'],  # Try different clients
                'player_skip': ['configs'],
            }
        },
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'
        }
    })
    
    try:
        # First, extract info to check duration
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Check if duration is too long
            duration_seconds = info.get('duration')
            if duration_seconds and duration_seconds > MAX_DURATION_MINUTES * 60:
                raise ValueError(ERROR_MESSAGES["duration_too_long"])
            
            # Check if file size estimation is available and too large
            if info.get('filesize') and info.get('filesize') > MAX_TELEGRAM_FILE_SIZE:
                raise ValueError(ERROR_MESSAGES["file_too_large"])
            
            # Download the file with retry mechanism
            try:
                # Use a custom YoutubeDL class with a patched _hook_progress method
                class SafeYoutubeDL(yt_dlp.YoutubeDL):
                    def _hook_progress(self, status):
                        # Call the original method
                        super()._hook_progress(status)
                        # Add a small delay after 'finished' status to ensure file operations complete
                        if status.get('status') == 'finished':
                            time.sleep(0.5)  # Small delay to allow file system operations to complete
                
                # Use our safer downloader
                with SafeYoutubeDL(ydl_opts) as safe_ydl:
                    safe_ydl.download([url])
            except Exception as download_error:
                logger.error(f"Error during download: {str(download_error)}")
                # If the error is related to file access, wait and retry
                if "process cannot access the file" in str(download_error):
                    logger.info("File access conflict detected, waiting before retry...")
                    await asyncio.sleep(2)  # Wait 2 seconds
                    # Try one more time with a different filename
                    temp_file = get_temp_filename()
                    ydl_opts['outtmpl'] = temp_file
                    with yt_dlp.YoutubeDL(ydl_opts) as retry_ydl:
                        retry_ydl.download([url])
                else:
                    raise
            
            # The actual output file has .mp3 extension added by the postprocessor
            actual_file = temp_file if temp_file.endswith(".mp3") else f"{temp_file}.mp3"
            
            # Wait a moment to ensure file is fully written and released
            await asyncio.sleep(0.5)
            
            # Verify the file exists and is accessible
            retry_count = 0
            while retry_count < 5 and (not os.path.exists(actual_file) or os.path.getsize(actual_file) == 0):
                logger.info(f"Waiting for file to be available: {actual_file} (attempt {retry_count+1}/5)")
                await asyncio.sleep(1)
                retry_count += 1
            
            if not os.path.exists(actual_file):
                raise FileNotFoundError(f"Downloaded file not found: {actual_file}")
            
            if os.path.getsize(actual_file) == 0:
                raise ValueError(f"Downloaded file is empty: {actual_file}")
            
            # Get metadata
            title = info.get('title', 'Unknown Title')
            artist = info.get('uploader', info.get('artist', 'Unknown Artist'))
            duration = format_duration(duration_seconds)
            
            return actual_file, title, artist, duration
    
    except Exception as e:
        logger.error(f"Error downloading from YouTube: {str(e)}")
        raise

async def search_soundcloud_api(query):
    """Search SoundCloud using direct API approach."""
    try:
        import aiohttp
        from urllib.parse import quote
        
        # Try to get a client_id from SoundCloud's main page
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        }
        
        async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as session:
            # Get client_id from SoundCloud's main page
            try:
                async with session.get('https://soundcloud.com') as response:
                    if response.status == 200:
                        content = await response.text()
                        # Look for client_id in the page
                        client_id_match = re.search(r'"client_id":"([^"]+)"', content)
                        if client_id_match:
                            client_id = client_id_match.group(1)
                            
                            # Use the API to search
                            api_url = f"https://api-v2.soundcloud.com/search/tracks?q={quote(query)}&client_id={client_id}&limit=10"
                            
                            async with session.get(api_url) as api_response:
                                if api_response.status == 200:
                                    data = await api_response.json()
                                    
                                    if 'collection' in data:
                                        results = []
                                        for track in data['collection']:
                                            if track.get('permalink_url'):
                                                results.append({
                                                    'title': track.get('title', 'Unknown'),
                                                    'artist': track.get('user', {}).get('username', 'Unknown'),
                                                    'url': track.get('permalink_url'),
                                                    'duration': track.get('duration', 0) // 1000 if track.get('duration') else 0
                                                })
                                        
                                        if results:
                                            logger.info(f"SoundCloud API search successful, found {len(results)} tracks")
                                            return results
            except Exception as e:
                logger.error(f"SoundCloud API search failed: {str(e)}")
                
    except Exception as e:
        logger.error(f"Error in SoundCloud API search: {str(e)}")
    
    return []

async def search_soundcloud(query):
    """Search for tracks on SoundCloud with improved error handling and multiple fallback methods."""
    
    # Method 1: Try SoundCloud API first
    logger.info(f"Trying SoundCloud API search for: {query}")
    results = await search_soundcloud_api(query)
    if results:
        logger.info(f"SoundCloud API search successful, found {len(results)} tracks")
        return results
    
    # Method 2: Try yt-dlp
    ydl_opts = get_base_ydl_opts()
    ydl_opts.update({
        'format': 'bestaudio/best',
        'extract_flat': True,
        'noplaylist': True,
        # Add headers to avoid 401 errors
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        },
        'extractor_args': {
            'soundcloud': {
                'client_id': None,  # Don't use client_id
            }
        }
    })
    
    try:
        # Method 2: Try yt-dlp with different approaches
        logger.info(f"Trying yt-dlp search for: {query}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Try different search methods to avoid 401 errors
            search_queries = [
                f'ytsearch15:{query} site:soundcloud.com',  # YouTube search for SoundCloud (most reliable)
                f'ytsearch15:"{query}" soundcloud',  # YouTube search with quotes and soundcloud keyword
                f'scsearch10:{query}',  # Direct SoundCloud search
            ]
            
            for search_query in search_queries:
                try:
                    logger.info(f"Trying yt-dlp search query: {search_query}")
                    info = ydl.extract_info(search_query, download=False)
                    
                    if info and 'entries' in info and info['entries']:
                        results = []
                        for entry in info['entries']:
                            if not entry:
                                continue
                            
                            # Only include SoundCloud results and avoid API URLs
                            url = entry.get('url', entry.get('webpage_url', ''))
                            if (url and 'soundcloud.com' in url and 
                                'api.soundcloud.com' not in url and
                                'soundcloud:tracks:' not in url):
                                
                                results.append({
                                    'title': entry.get('title', 'Unknown Title'),
                                    'artist': entry.get('uploader', entry.get('channel', 'Unknown Artist')),
                                    'url': url,
                                    'duration': format_duration(entry.get('duration', 0)),
                                })
                                
                                # Limit to 5 results
                                if len(results) >= 5:
                                    break
                        
                        if results:
                            logger.info(f"Found {len(results)} SoundCloud tracks via yt-dlp")
                            return results
                            
                except Exception as search_error:
                    logger.warning(f"yt-dlp search method failed: {search_query} - {str(search_error)}")
                    continue
            
            # If all yt-dlp search methods failed, try web scraping as fallback
            logger.warning("All yt-dlp search methods failed, trying web scraping fallback...")
            
        # Fallback to web scraping if yt-dlp failed
        logger.info(f"Trying web scraping search for: {query}")
        results = await search_soundcloud_web_scraping(query)
        if results:
            logger.info(f"Web scraping fallback successful, found {len(results)} tracks")
            return results
        
        # Method 3: Try simple YouTube search as final fallback
        logger.info(f"Trying YouTube search as final fallback for: {query}")
        try:
            simple_ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': True,
            }
            
            with yt_dlp.YoutubeDL(simple_ydl_opts) as ydl:
                youtube_query = f'ytsearch10:{query}'
                logger.info(f"Trying YouTube fallback search: {youtube_query}")
                
                info = ydl.extract_info(youtube_query, download=False)
                
                if info and 'entries' in info and info['entries']:
                    results = []
                    for entry in info['entries']:
                        if not entry:
                            continue
                        
                        # Convert YouTube results to SoundCloud-like format
                        url = entry.get('url', entry.get('webpage_url', ''))
                        title = entry.get('title', 'Unknown')
                        uploader = entry.get('uploader', entry.get('channel', 'Unknown'))
                        duration = entry.get('duration', 0)
                        
                        if url and 'youtube.com' in url:
                            results.append({
                                'title': title,
                                'artist': uploader,
                                'url': url,
                                'duration': duration,
                                'platform': 'youtube'  # Mark as YouTube result
                            })
                    
                    if results:
                        logger.info(f"YouTube fallback successful, found {len(results)} tracks")
                        return results
                        
        except Exception as yt_error:
            logger.error(f"YouTube fallback search failed: {str(yt_error)}")
        
        # If everything failed, return empty list
        logger.warning("All search methods failed (SoundCloud API, yt-dlp, web scraping, YouTube)")
        return []
            
    except Exception as e:
        logger.error(f"Error in yt-dlp search: {str(e)}")
        # Try web scraping as final fallback
        logger.info("Trying web scraping as final fallback due to yt-dlp error...")
        try:
            results = await search_soundcloud_web_scraping(query)
            if results:
                logger.info(f"Web scraping fallback successful after yt-dlp error, found {len(results)} tracks")
                return results
        except Exception as scraping_error:
            logger.error(f"Web scraping fallback also failed: {str(scraping_error)}")
        
        return []

async def search_soundcloud_web_scraping(query):
    """Fallback web scraping search for SoundCloud."""
    try:
        import aiohttp
        from urllib.parse import quote
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        }
        
        search_url = f"https://soundcloud.com/search?q={quote(query)}"
        
        async with aiohttp.ClientSession(headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as session:
            async with session.get(search_url) as response:
                if response.status == 200:
                    content = await response.text()
                    
                    # Extract track URLs from HTML
                    patterns = [
                        r'"permalink_url":"(https://soundcloud\.com/[^"]+)"[^}]*?"title":"([^"]+)"[^}]*?"username":"([^"]+)"',
                        r'href="(https://soundcloud\.com/[^"]+)"[^>]*title="([^"]*)"',
                    ]
                    
                    tracks = []
                    found_urls = set()
                    
                    for pattern in patterns:
                        matches = re.findall(pattern, content, re.IGNORECASE)
                        
                        for match in matches:
                            if len(match) >= 2:
                                url = match[0]
                                title = match[1] if len(match) > 1 else "Unknown"
                                artist = match[2] if len(match) > 2 else "Unknown"
                                
                                # Filter valid track URLs
                                if (url not in found_urls and 
                                    'soundcloud.com' in url and
                                    'api.soundcloud.com' not in url and
                                    not url.endswith('/tracks') and
                                    not url.endswith('/sets')):
                                    
                                    found_urls.add(url)
                                    
                                    tracks.append({
                                        'title': title.replace('\\u0026', '&').replace('\\/', '/').strip(),
                                        'artist': artist.replace('\\u0026', '&').replace('\\/', '/').strip(),
                                        'url': url,
                                        'duration': None,
                                    })
                                    
                                    if len(tracks) >= 5:
                                        break
                        
                        if len(tracks) >= 5:
                            break
                    
                    if tracks:
                        logger.info(f"Found {len(tracks)} tracks via web scraping")
                        return tracks
        
        return []
        
    except Exception as e:
        logger.warning(f"Web scraping search failed: {str(e)}")
        return []

async def download_from_soundcloud(url):
    """Download audio from SoundCloud with improved file handling and 401 error prevention."""
    temp_file = get_temp_filename_without_extension()  # Don't add .mp3 extension here
    
    # Check if URL is an API URL and reject it
    if 'api.soundcloud.com' in url or 'soundcloud:tracks:' in url:
        logger.error(f"Received API URL instead of regular track URL: {url}")
        raise ValueError("Invalid SoundCloud URL: API URLs are not supported")
    
    # Create a custom yt-dlp hook to handle file operations safely
    def my_hook(d):
        if d['status'] == 'finished':
            logger.info(f"Download finished: {d['filename']}")
    
    ydl_opts = get_base_ydl_opts()
    ydl_opts.update({
        'format': 'best[ext=mp3]/best',  # Prefer MP3 format
        'outtmpl': temp_file,
        'noplaylist': True,  # Only download single track, not playlist
        'progress_hooks': [my_hook],
        # Add headers to avoid 401 errors
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Referer': 'https://soundcloud.com/',
        },
        # Force yt-dlp to use web scraping instead of API
        'extractor_args': {
            'soundcloud': {
                'client_id': None,  # Don't use client_id
            }
        },
        # Additional options to handle authentication issues
        'cookiefile': None,
        'no_check_certificate': True,
    })
    
    try:
        # First, extract info to check duration
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Check if duration is too long
            duration_seconds = info.get('duration')
            if duration_seconds and duration_seconds > MAX_DURATION_MINUTES * 60:
                raise ValueError(ERROR_MESSAGES["duration_too_long"])
            
            # Download the file with retry mechanism
            try:
                # Use a custom YoutubeDL class with a patched _hook_progress method
                class SafeYoutubeDL(yt_dlp.YoutubeDL):
                    def _hook_progress(self, status):
                        # Call the original method
                        super()._hook_progress(status)
                        # Add a small delay after 'finished' status to ensure file operations complete
                        if status.get('status') == 'finished':
                            time.sleep(0.5)  # Small delay to allow file system operations to complete
                
                # Use our safer downloader
                with SafeYoutubeDL(ydl_opts) as safe_ydl:
                    safe_ydl.download([url])
            except Exception as download_error:
                logger.error(f"Error during download: {str(download_error)}")
                # If the error is related to file access, wait and retry
                if "process cannot access the file" in str(download_error):
                    logger.info("File access conflict detected, waiting before retry...")
                    await asyncio.sleep(2)  # Wait 2 seconds
                    # Try one more time with a different filename
                    temp_file = get_temp_filename()
                    ydl_opts['outtmpl'] = temp_file
                    with yt_dlp.YoutubeDL(ydl_opts) as retry_ydl:
                        retry_ydl.download([url])
                else:
                    raise
            
            # The actual output file has .mp3 extension added by the postprocessor
            actual_file = temp_file if temp_file.endswith(".mp3") else f"{temp_file}.mp3"
            
            # Wait a moment to ensure file is fully written and released
            await asyncio.sleep(0.5)
            
            # Verify the file exists and is accessible
            retry_count = 0
            while retry_count < 5 and (not os.path.exists(actual_file) or os.path.getsize(actual_file) == 0):
                logger.info(f"Waiting for file to be available: {actual_file} (attempt {retry_count+1}/5)")
                await asyncio.sleep(1)
                retry_count += 1
            
            if not os.path.exists(actual_file):
                raise FileNotFoundError(f"Downloaded file not found: {actual_file}")
            
            if os.path.getsize(actual_file) == 0:
                raise ValueError(f"Downloaded file is empty: {actual_file}")
            
            # Get metadata
            title = info.get('title', 'Unknown Title')
            artist = info.get('uploader', info.get('artist', 'Unknown Artist'))
            duration = format_duration(duration_seconds)
            
            return actual_file, title, artist, duration
    
    except Exception as e:
        logger.error(f"Error downloading from SoundCloud: {str(e)}")
        raise

async def download_from_tiktok(url):
    """Download audio from TikTok video."""
    file_path = None
    try:
        # Ensure temp directory exists
        temp_dir = create_temp_dir()
        logger.info(f"Temporary directory: {temp_dir}")
        
        # Create a unique filename for this download
        timestamp = int(time.time())
        output_template = os.path.join(temp_dir, f"tiktok_audio_{timestamp}.%(ext)s")
        logger.info(f"Output template: {output_template}")
        
        # Use yt-dlp to download and convert to MP3 in one step with higher quality
        ydl_opts = {
            'ffmpeg_location': FFMPEG_PATH,
            'ffprobe_location': FFPROBE_PATH,
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',  # Highest quality for better recognition
            }],
            'outtmpl': output_template,
            'quiet': False,  # Set to False to see more detailed logs
            'no_warnings': False,  # Show warnings
            'extract_flat': False,
            'noplaylist': True,
            'ignoreerrors': False,
            'forceurl': False,
            'forcetitle': False,
            'forceduration': False,
            'forcethumbnail': False,
            'forcedescription': False,
            'forcefilename': False,
            'forceformat': False,
            'forcejson': False,
            'verbose': True,  # Enable verbose output
            'logger': logging.getLogger(__name__)  # Use our logger
        }
        
        logger.info(f"Starting download from TikTok URL: {url}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            try:
                # Download and convert to MP3
                logger.info("Extracting video info...")
                info = ydl.extract_info(url, download=True)
                logger.info(f"Extraction completed. Info: {info}")
                
                # Get the final MP3 file path
                file_path = output_template.replace('.%(ext)s', '.mp3')
                logger.info(f"Expected output file: {file_path}")
                
                # Check if file exists
                if not os.path.exists(file_path):
                    # Try to find the file with a different extension
                    logger.warning("File not found with .mp3 extension, trying other formats...")
                    for ext in ['.mp3', '.m4a', '.webm', '.mp4', '.m4a', '.ogg', '.wav']:
                        alt_path = output_template.replace('.%(ext)s', ext)
                        if os.path.exists(alt_path):
                            file_path = alt_path
                            logger.info(f"Found file with extension {ext}: {file_path}")
                            break
                    else:
                        raise FileNotFoundError(f"Converted audio file not found in {temp_dir}. Contents: {os.listdir(temp_dir)}")
                
                # Check file size
                file_size = os.path.getsize(file_path)
                logger.info(f"File size: {file_size} bytes")
                
                if file_size == 0:
                    raise ValueError("Downloaded file is empty (0 bytes)")
                    
                if file_size > MAX_TELEGRAM_FILE_SIZE:
                    os.remove(file_path)
                    raise ValueError(f"File size ({format_file_size(file_size)}) exceeds Telegram's limit ({format_file_size(MAX_TELEGRAM_FILE_SIZE)})")
                
                logger.info(f"Successfully downloaded and processed: {file_path}")
                return file_path
                
            except yt_dlp.utils.DownloadError as e:
                error_msg = f"Download error: {str(e)}"
                logger.error(error_msg, exc_info=True)
                if 'Private video' in str(e):
                    raise Exception("Це приватне відео з TikTok і його не можна завантажити")
                elif 'Video unavailable' in str(e):
                    raise Exception("Це відео з TikTok недоступне")
                elif 'This video is not available' in str(e):
                    raise Exception("Це відео з TikTok недоступне у вашому регіоні або було видалено")
                elif 'Sign in to confirm you' in str(e):
                    raise Exception("Це відео з TikTok вимагає підтвердження віку. Будь ласка, увійдіть у свій акаунт TikTok у браузері та спробуйте ще раз.")
                else:
                    raise Exception(f"Помилка завантаження з TikTok: {str(e)}")
                
    except Exception as e:
        logger.error(f"Error downloading from TikTok: {str(e)}", exc_info=True)
        # Check if the error is related to age restriction
        if 'age-restricted' in str(e).lower() or 'вікові обмеження' in str(e).lower():
            raise Exception("Це відео має вікові обмеження і не може бути завантажене.")
        raise Exception(f"Не вдалося завантажити аудіо з TikTok: {str(e)}")
        
    # Note: File cleanup is handled by the calling function (handle_url)
    # to ensure the file is not deleted before it's sent to the user

async def download_from_spotify(url):
    """Download audio from Spotify (actually searches YouTube for the same track)."""
    global spotify_client
    
    # Try to initialize client if it's not already set
    if not spotify_client:
        logger.info("Spotify client not initialized. Attempting to initialize...")
        spotify_client = initialize_spotify_client()
        
        if not spotify_client:
            raise ValueError("❌ Spotify API credentials not set or invalid. Spotify downloads temporarily unavailable. @phasegym_bot")
    
    try:
        logger.info(f"Processing Spotify URL: {url}")
        # Extract Spotify track/album/playlist ID
        track_id = None
        track_name = None
        artist_name = None
        duration_seconds = 0
        
        # Track URL pattern
        track_match = re.search(r'spotify\.com/track/([a-zA-Z0-9]+)', url)
        if track_match:
            try:
                track_id = track_match.group(1)
                logger.info(f"Extracted track ID: {track_id}")
                # Get track info from Spotify
                track_info = spotify_client.track(track_id)
                track_name = track_info['name']
                artist_name = track_info['artists'][0]['name']
                duration_ms = track_info['duration_ms']
                duration_seconds = duration_ms / 1000
                logger.info(f"Found track: {track_name} by {artist_name}")
            except Exception as e:
                logger.error(f"Error fetching track data: {str(e)}")
                raise ValueError(f"Не вдалося отримати інформацію про трек: {str(e)}")
        
        # Album URL pattern - get first track
        album_match = re.search(r'spotify\.com/album/([a-zA-Z0-9]+)', url)
        if album_match and not track_id:
            try:
                album_id = album_match.group(1)
                logger.info(f"Extracted album ID: {album_id}")
                album_tracks = spotify_client.album_tracks(album_id)
                if album_tracks and album_tracks['items']:
                    first_track = album_tracks['items'][0]
                    track_id = first_track['id']
                    track_name = first_track['name']
                    artist_name = first_track['artists'][0]['name']
                    # Get full track details for duration
                    track_info = spotify_client.track(track_id)
                    duration_ms = track_info['duration_ms']
                    duration_seconds = duration_ms / 1000
                    logger.info(f"Found album track: {track_name} by {artist_name}")
                else:
                    raise ValueError("Альбом не містить треків або недоступний.")
            except Exception as e:
                logger.error(f"Error fetching album data: {str(e)}")
                raise ValueError(f"Не вдалося отримати інформацію про альбом: {str(e)}")
        
        # Playlist URL pattern - get first track
        playlist_match = re.search(r'spotify\.com/playlist/([a-zA-Z0-9]+)', url)
        if playlist_match and not track_id:
            try:
                playlist_id = playlist_match.group(1)
                logger.info(f"Extracted playlist ID: {playlist_id}")
                playlist_tracks = spotify_client.playlist_items(playlist_id, limit=1)
                if playlist_tracks and playlist_tracks['items'] and playlist_tracks['items'][0]['track']:
                    first_track = playlist_tracks['items'][0]['track']
                    track_id = first_track['id']
                    track_name = first_track['name']
                    artist_name = first_track['artists'][0]['name']
                    duration_ms = first_track['duration_ms']
                    duration_seconds = duration_ms / 1000
                    logger.info(f"Found playlist track: {track_name} by {artist_name}")
                else:
                    raise ValueError("Плейлист не містить треків або недоступний.")
            except Exception as e:
                logger.error(f"Error fetching playlist data: {str(e)}")
                raise ValueError(f"Не вдалося отримати інформацію про плейлист: {str(e)}")
        
        # Verify track data
        if not track_id or not track_name or not artist_name:
            raise ValueError("Непідтримуваний формат посилання Spotify або неможливо знайти треки.")
        
        # Check if duration is too long
        if duration_seconds > MAX_DURATION_MINUTES * 60:
            raise ValueError(ERROR_MESSAGES["duration_too_long"])
        
        # Create a search query for YouTube
        search_query = f"{artist_name} - {track_name} audio"
        logger.info(f"Searching YouTube for: {search_query}")
        
        # Use yt-dlp to search and download from YouTube
        temp_file = get_temp_filename()
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': temp_file,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'default_search': 'ytsearch',
            'noplaylist': True,
            'quiet': False,
            'no_warnings': False,
            'ffmpeg_location': FFMPEG_PATH,
            'prefer_ffmpeg': True,
        }
        
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # Use ytsearch to find the video
                ydl.download([f"ytsearch1:{search_query}"])
                
                # The actual output file has .mp3 extension added by the postprocessor
                actual_file = temp_file if temp_file.endswith(".mp3") else f"{temp_file}.mp3"
                
                if not os.path.exists(actual_file):
                    raise ValueError("Файл не був завантажений. Можливо, не вдалося знайти відповідний трек на YouTube.")
                
                # Format duration
                duration = format_duration(duration_seconds)
                
                logger.info(f"Successfully downloaded: {track_name} by {artist_name}")
                return actual_file, track_name, artist_name, duration
        except Exception as e:
            logger.error(f"Error downloading from YouTube: {str(e)}")
            raise ValueError(f"Помилка завантаження з YouTube: {str(e)}")
    
    except Exception as e:
        logger.error(f"Error processing Spotify URL: {str(e)}")
        # Перевірка, чи це помилка авторизації Spotify
        if "unauthorized" in str(e).lower() or "invalid" in str(e).lower() and "client" in str(e).lower():
            # Спробуємо переініціалізувати клієнт Spotify
            logger.info("Trying to reinitialize Spotify client...")
            spotify_client = None
            spotify_client = initialize_spotify_client()
            if not spotify_client:
                raise ValueError("❌ Spotify API недоступний. Можливо, закінчився термін дії токена. Будь ласка, спробуйте пізніше. @phasegym_bot")
        
        # Якщо це не вдалося, поверніть первісну помилку
        raise ValueError(f"❌ Помилка при обробці Spotify URL: {str(e)}. @phasegym_bot")
