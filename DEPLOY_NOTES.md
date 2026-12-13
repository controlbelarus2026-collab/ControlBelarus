# Развёртывание на Render

Build Command: `pip install -r requirements.txt`

Start Command: `gunicorn wsgi:app`

Добавьте переменные окружения `TELEGRAM_BOT_TOKEN`, `STOP_SECRET` и `COOKIE_SECURE=1`. Для сохранения SQLite между перезапусками используйте Persistent Disk и задайте `DATABASE_PATH=/var/data/stopcontrol.db`.

В BotFather настройте Telegram Mini App с HTTPS-адресом сайта. Авторизация доступна только при открытии через Telegram Mini App. Сервер проверяет подпись initData и время её создания.

При запуске существующая SQLite-база мигрирует автоматически: добавляются поля Telegram без удаления существующих остановок, голосов и рейтингов.
