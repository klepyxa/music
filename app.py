import os
from flask import Flask, jsonify, render_template_string, url_for

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "default_secret_key")

# HTML template for the index page
INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html data-bs-theme="dark">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Бот для завантаження музики</title>
    <link href="https://cdn.replit.com/agent/bootstrap-agent-dark-theme.min.css" rel="stylesheet">
    <style>
        body {
            display: flex;
            flex-direction: column;
            min-height: 100vh;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .main-content {
            flex: 1;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .card {
            max-width: 500px;
            margin: 0 auto;
            box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
        }
        .bot-logo {
            max-width: 150px;
            margin: 0 auto;
        }
        .status-badge {
            font-size: 1rem;
        }
        footer {
            margin-top: auto;
            padding: 20px 0;
        }
    </style>
</head>
<body>
    <div class="container main-content py-5">
        <div class="card">
            <div class="card-header text-center">
                <h2>Бот для завантаження музики</h2>
            </div>
            <div class="card-body text-center">
                <div class="my-4">
                    <svg class="bot-logo" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
                        <path d="M12 2C6.48 2 2 6.48 2 12C2 17.52 6.48 22 12 22C17.52 22 22 17.52 22 12C22 6.48 17.52 2 12 2ZM16.64 8.8C16.49 10.38 15.84 14.22 15.51 15.99C15.37 16.74 15.09 16.99 14.83 17.02C14.25 17.07 13.81 16.64 13.25 16.27C12.37 15.69 11.87 15.33 11.02 14.77C10.03 14.12 10.67 13.76 11.24 13.18C11.39 13.03 13.95 10.7 14 10.49C14.0069 10.4474 14.0069 10.4039 14 10.36C13.9884 10.3228 13.9654 10.2907 13.935 10.2679C13.9047 10.2451 13.8687 10.2329 13.83 10.233C13.77 10.233 13.69 10.28 13.61 10.33C13.51 10.39 12.32 11.16 10.04 12.61C9.62 12.89 9.25 13.03 8.91 13.02C8.54 13.01 7.84 12.81 7.3 12.64C6.64 12.43 6.13 12.32 6.17 11.97C6.19 11.78 6.45 11.59 6.94 11.39C9.38 10.16 11.01 9.33 11.85 8.91C14.1 7.72 14.63 7.55 15 7.54C15.1 7.54 15.33 7.57 15.49 7.7C15.61 7.82 15.63 7.97 15.64 8.08C15.63 8.19 15.65 8.56 15.64 8.8H16.64Z" fill="#597df5" />
                    </svg>
                </div>
                <h3 class="mb-4">Сервіс завантаження музики</h3>
                <p class="lead">Цей сервіс розміщує Telegram-бота, який може завантажувати музику з:</p>
                <ul class="list-group list-group-flush mb-4 text-start">
                    <li class="list-group-item">✅ YouTube</li>
                    <li class="list-group-item">✅ SoundCloud</li>
                    <li class="list-group-item">✅ Spotify</li>
                </ul>
                <p>Відправте боту посилання на музику для її завантаження у вигляді аудіофайлу.</p>
                <div class="mt-4">
                    <span class="badge bg-success status-badge">Бот онлайн</span>
                </div>
            </div>
            <div class="card-footer text-center">
                <p>Знайдіть бота в Telegram: <a href="https://t.me/phasegym_bot" target="_blank">@phasegym_bot</a></p>
            </div>
        </div>
    </div>
    <footer class="bg-dark text-center text-light">
        <div class="container">
            <p class="mb-0">© 2025 Бот для завантаження музики. Працює на Replit.</p>
        </div>
    </footer>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
'''

@app.route('/')
def index():
    """Main landing page for the bot service"""
    return render_template_string(INDEX_TEMPLATE)

@app.route('/health')
def health():
    """Health check endpoint for the bot service"""
    return jsonify({
        "status": "healthy",
        "service": "telegram-music-downloader-bot"
    })

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
