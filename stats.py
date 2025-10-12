"""
Модуль для збору та аналізу статистики використання бота.
Зберігає інформацію про завантаження та запити користувачів.
"""

import os
import json
import logging
from datetime import datetime
from collections import defaultdict, Counter

# Налаштування логування
logger = logging.getLogger(__name__)

# Шлях до файлу зі статистикою
STATS_FILE = "user_stats.json"

# Структура даних для статистики
# {
#   "users": {
#     "user_id": {
#       "downloads": {
#         "total": 0,
#         "youtube": 0,
#         "spotify": 0,
#         "soundcloud": 0,
#         "tiktok": 0
#       },
#       "tracks": {
#         "track_id": {
#           "title": "Назва треку",
#           "artist": "Виконавець",
#           "platform": "youtube/spotify/soundcloud/tiktok",
#           "count": 1,
#           "last_download": "2025-05-05 10:00:00"
#         }
#       },
#       "first_seen": "2025-05-05 10:00:00",
#       "last_seen": "2025-05-05 10:00:00"
#     }
#   },
#   "global": {
#     "total_downloads": 0,
#     "platforms": {
#       "youtube": 0,
#       "spotify": 0,
#       "soundcloud": 0,
#       "tiktok": 0
#     },
#     "popular_tracks": [
#       {
#         "track_id": "track_id",
#         "title": "Назва треку",
#         "artist": "Виконавець",
#         "platform": "youtube/spotify/soundcloud",
#         "count": 10
#       }
#     ],
#     "daily_stats": {
#       "2025-05-05": {
#         "downloads": 5,
#         "unique_users": 3
#       }
#     }
#   }
# }

# Ініціалізація структури статистики
stats_data = {
    "users": {},
    "global": {
        "total_downloads": 0,
        "platforms": {
            "youtube": 0,
            "spotify": 0,
            "soundcloud": 0,
            "tiktok": 0
        },
        "popular_tracks": [],
        "daily_stats": {}
    }
}

def load_stats():
    """Завантаження статистики з файлу."""
    global stats_data
    try:
        if os.path.exists(STATS_FILE):
            with open(STATS_FILE, 'r', encoding='utf-8') as f:
                stats_data = json.load(f)
            logger.info(f"Статистика завантажена з {STATS_FILE}")
        else:
            logger.info(f"Файл статистики {STATS_FILE} не знайдено, використовуємо порожню статистику")
    except Exception as e:
        logger.error(f"Помилка завантаження статистики: {e}")

def save_stats():
    """Збереження статистики у файл."""
    try:
        with open(STATS_FILE, 'w', encoding='utf-8') as f:
            json.dump(stats_data, f, ensure_ascii=False, indent=2)
        logger.info(f"Статистика збережена у {STATS_FILE}")
    except Exception as e:
        logger.error(f"Помилка збереження статистики: {e}")

def update_user_seen(user_id):
    """Оновлення часу останнього використання бота користувачем."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if str(user_id) not in stats_data["users"]:
        stats_data["users"][str(user_id)] = {
            "downloads": {
                "total": 0,
                "youtube": 0,
                "spotify": 0,
                "soundcloud": 0,
                "tiktok": 0
            },
            "tracks": {},
            "first_seen": now,
            "last_seen": now
        }
    else:
        stats_data["users"][str(user_id)]["last_seen"] = now

def get_track_key(title, artist):
    """Створення унікального ключа для треку."""
    return f"{artist.lower().strip()} - {title.lower().strip()}"

def record_download(user_id, title, artist, platform):
    """Запис інформації про завантаження треку."""
    update_user_seen(user_id)
    
    # Поточна дата і час
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    datetime_str = now.strftime("%Y-%m-%d %H:%M:%S")
    
    # Ключ треку для ідентифікації однакових треків
    track_key = get_track_key(title, artist)
    
    # Оновлення статистики користувача
    user_stats = stats_data["users"][str(user_id)]
    user_stats["downloads"]["total"] += 1
    user_stats["downloads"][platform] += 1
    
    if track_key not in user_stats["tracks"]:
        user_stats["tracks"][track_key] = {
            "title": title,
            "artist": artist,
            "platform": platform,
            "count": 1,
            "last_download": datetime_str
        }
    else:
        user_stats["tracks"][track_key]["count"] += 1
        user_stats["tracks"][track_key]["last_download"] = datetime_str
    
    # Оновлення глобальної статистики
    stats_data["global"]["total_downloads"] += 1
    stats_data["global"]["platforms"][platform] += 1
    
    # Оновлення щоденної статистики
    if date_str not in stats_data["global"]["daily_stats"]:
        stats_data["global"]["daily_stats"][date_str] = {
            "downloads": 0,
            "unique_users": 0,
            "users": []
        }
    
    stats_data["global"]["daily_stats"][date_str]["downloads"] += 1
    
    # Перевірка унікальних користувачів за день
    daily_stats = stats_data["global"]["daily_stats"][date_str]
    if str(user_id) not in daily_stats.get("users", []):
        if "users" not in daily_stats:
            daily_stats["users"] = []
        daily_stats["users"].append(str(user_id))
        daily_stats["unique_users"] = len(daily_stats["users"])
    
    # Оновлення популярних треків
    update_popular_tracks()
    
    # Зберігання оновленої статистики
    save_stats()

def update_popular_tracks(limit=10):
    """Оновлення списку популярних треків."""
    # Збір інформації про всі треки
    all_tracks = []
    for user_id, user_data in stats_data["users"].items():
        for track_key, track_info in user_data["tracks"].items():
            all_tracks.append({
                "key": track_key,
                "title": track_info["title"],
                "artist": track_info["artist"],
                "platform": track_info["platform"],
                "count": track_info["count"]
            })
    
    # Підрахунок загальної кількості завантажень для кожного треку
    track_counter = defaultdict(int)
    track_info = {}
    
    for track in all_tracks:
        track_counter[track["key"]] += track["count"]
        if track["key"] not in track_info:
            track_info[track["key"]] = {
                "title": track["title"],
                "artist": track["artist"],
                "platform": track["platform"]
            }
    
    # Створення відсортованого списку популярних треків
    popular_tracks = []
    for track_key, count in sorted(track_counter.items(), key=lambda x: x[1], reverse=True)[:limit]:
        popular_tracks.append({
            "key": track_key,
            "title": track_info[track_key]["title"],
            "artist": track_info[track_key]["artist"],
            "platform": track_info[track_key]["platform"],
            "count": count
        })
    
    stats_data["global"]["popular_tracks"] = popular_tracks

def get_user_stats(user_id):
    """Отримання статистики користувача."""
    if str(user_id) not in stats_data["users"]:
        return None
    
    user_stats = stats_data["users"][str(user_id)]
    
    # Форматування даних для відображення
    formatted_stats = {
        "downloads": user_stats["downloads"],
        "top_tracks": []
    }
    
    # Отримання топ-5 треків користувача
    top_tracks = sorted(
        [{"key": k, **v} for k, v in user_stats["tracks"].items()],
        key=lambda x: x["count"],
        reverse=True
    )[:5]
    
    formatted_stats["top_tracks"] = top_tracks
    
    return formatted_stats

def get_global_stats():
    """Отримання глобальної статистики."""
    # Останні 7 днів статистики
    days = sorted(list(stats_data["global"]["daily_stats"].keys()))[-7:]
    daily_data = {day: stats_data["global"]["daily_stats"][day] for day in days if day in stats_data["global"]["daily_stats"]}
    
    return {
        "total_downloads": stats_data["global"]["total_downloads"],
        "platforms": stats_data["global"]["platforms"],
        "popular_tracks": stats_data["global"]["popular_tracks"][:5],
        "daily_stats": daily_data
    }

# Завантаження статистики при імпорті модуля
load_stats()