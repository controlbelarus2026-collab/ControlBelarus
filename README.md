# СтопКонтроль

Flask + SQLite + MapLibre. Вход и регистрация выполняются только через Telegram Mini App. Карта автоматически загружает остановки через `/api/stops`.

## Локальный запуск (Windows)

```powershell
py -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
set TELEGRAM_BOT_TOKEN=токен_вашего_бота
python app.py
```

## Render

Команды Render оставьте без изменений:

- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn wsgi:app`

В Render → Environment добавьте:

- `TELEGRAM_BOT_TOKEN` — токен Telegram-бота (не публикуйте его в GitHub и не отправляйте в чат).
- `STOP_SECRET` — длинная случайная строка для подписи сессий.
- `COOKIE_SECURE=1` — включить защищённые HTTPS-cookie на Render.
- `DATABASE_PATH` — при необходимости путь к SQLite-файлу на Persistent Disk, например `/var/data/stopcontrol.db`.

В BotFather настройте Mini App и укажите HTTPS-адрес вашего Render-сайта. Открывать сайт для входа нужно из кнопки Telegram-бота, которая запускает Mini App. Обычный браузер не сможет выполнить вход.

## Авторизация

Сервер проверяет подпись `Telegram.WebApp.initData` с помощью `TELEGRAM_BOT_TOKEN`, а также срок действия `auth_date`. Идентификатор пользователя берётся только из подписанных Telegram-данных. При первом входе создаётся профиль; последующие входы используют тот же Telegram ID.

При запуске существующая SQLite-база автоматически дополняется полями Telegram. Таблицы остановок, голосов, рейтингов и уведомлений не удаляются. Старые записи пользователей сохраняются; для входа через Telegram у них пока нет привязки к Telegram ID, поэтому Telegram создаст отдельный профиль.

## Структура

```text
app.py
wsgi.py
import_stops.py
requirements.txt
static/
  style.css
  map.js
  manifest.json
  img/
templates/
  base.html
  map.html
  login.html
  register.html
  city.html
  profile.html
  error.html
```

Панель администратора и связанные маршруты отсутствуют. Остановки импортируются из OpenStreetMap, если таблица `stops` пуста. Данные OpenStreetMap распространяются по ODbL.
