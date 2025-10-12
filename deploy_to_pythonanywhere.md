# Інструкція з розгортання на PythonAnywhere

PythonAnywhere надає безкоштовний хостинг для Python додатків, включаючи Telegram ботів. Ця інструкція допоможе вам розгорнути бота, щоб він працював 24/7.

## Крок 1: Створіть обліковий запис на PythonAnywhere

1. Перейдіть на [PythonAnywhere](https://www.pythonanywhere.com/) і зареєструйте безкоштовний акаунт
2. Після реєстрації увійдіть у свій акаунт

## Крок 2: Завантажте файли на PythonAnywhere

1. У Dashboard PythonAnywhere натисніть на вкладку "Files"
2. Створіть новий каталог для вашого бота: натисніть "New directory" і назвіть його `telegram_music_bot`
3. Перейдіть до цього каталогу
4. Завантажте кожен Python файл з вашого проекту:
   - Натисніть "Upload a file"
   - Виберіть наступні файли з вашого комп'ютера (попередньо завантажені з Replit):
     - app.py
     - bot.py
     - bot_watchdog.py
     - config.py
     - downloader.py
     - keep_alive.py
     - main.py
     - ping_bot.py
     - run_bot.py
     - start_bot.py
     - stats.py
     - utils.py
5. Створіть папку `temp_downloads` для тимчасових файлів:
   - Натисніть "New directory" і назвіть його `temp_downloads`

## Крок 3: Налаштування змінних середовища

1. Перейдіть на вкладку "Dashboard"
2. У розділі "Consoles" натисніть "Bash" для відкриття консолі
3. У консолі створіть файл з змінними середовища:

```bash
cd ~/telegram_music_bot
echo 'TELEGRAM_TOKEN="ваш_токен_тут"' > .env
echo 'SPOTIFY_CLIENT_ID="ваш_spotify_id_тут"' >> .env
echo 'SPOTIFY_CLIENT_SECRET="ваш_spotify_секрет_тут"' >> .env
chmod 600 .env  # Обмеження доступу для безпеки
```

## Крок 4: Встановлення залежностей

У тій же консолі Bash введіть:

```bash
pip3 install --user python-telegram-bot ffmpeg-python flask gunicorn psycopg2-binary requests spotipy yt-dlp
```

## Крок 5: Створення завдання для запуску бота в фоновому режимі

1. Перейдіть на вкладку "Tasks" в Dashboard PythonAnywhere
2. У розділі "Schedule" створіть нове завдання:
   - Виберіть час через кілька хвилин від поточного
   - У полі "Command" введіть:

```bash
cd ~/telegram_music_bot && source .env && python3 run_bot.py
```

3. Натисніть "Create"

## Крок 6: Налаштування "Always-on task" (для забезпечення постійної роботи)

1. У консолі Bash створіть файл для фонового запуску:

```bash
cd ~/telegram_music_bot
cat > run_forever.sh << 'EOF'
#!/bin/bash
source .env
cd ~/telegram_music_bot
while true; do
    python3 run_bot.py
    echo "Bot stopped, restarting in 10 seconds..."
    sleep 10
done
EOF
chmod +x run_forever.sh
```

2. Для безкоштовного акаунту, налаштуйте запуск в фоновому режимі:

```bash
cd ~/telegram_music_bot
nohup ./run_forever.sh > bot_log.txt 2>&1 &
```

## Крок 7: Перевірка роботи бота

1. Відкрийте Telegram і відправте команду /start вашому боту
2. Бот повинен відповісти привітальним повідомленням

## Додаткова інформація

- Безкоштовний акаунт PythonAnywhere має обмеження на зовнішні HTTP запити (крім білого списку), але запити до API Telegram дозволені
- Для перегляду логів бота, використовуйте команду в консолі Bash:
  ```bash
  tail -f ~/telegram_music_bot/bot_log.txt
  ```
- Якщо бот зупинився, ви можете перезапустити його з консолі Bash:
  ```bash
  cd ~/telegram_music_bot
  pkill -f run_bot.py
  nohup ./run_forever.sh > bot_log.txt 2>&1 &
  ```

## Обмеження безкоштовного плану PythonAnywhere

- Обмежений дисковий простір (до 512 МБ)
- Обмежений час CPU (низький пріоритет)
- Зовнішні запити HTTP обмежені до білого списку (але Telegram API в білому списку)
- Якщо ви потребуєте більше ресурсів, розгляньте можливість переходу на платний план