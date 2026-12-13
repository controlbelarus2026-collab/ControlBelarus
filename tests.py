"""Тесты Telegram Mini App авторизации и сохранения SQLite-данных."""
import hashlib
import hmac
import json
import os
import tempfile
import unittest
from urllib.parse import urlencode

from app import create_app


class TelegramAuthTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp.name, "test.db")
        self.token = "123456:TEST_TOKEN_FOR_UNIT_TESTS"
        os.environ["TELEGRAM_BOT_TOKEN"] = self.token
        os.environ["STOP_SECRET"] = "test-secret-key-for-sessions"
        self.now = 1_800_000_000
        self.app = create_app(self.db_path, log=False, clock=lambda: self.now, auto_import=False)
        self.app.config.update(TESTING=True, SESSION_COOKIE_SECURE=False)
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp.cleanup()
        os.environ.pop("TELEGRAM_BOT_TOKEN", None)
        os.environ.pop("STOP_SECRET", None)

    def init_data(self, user_id=12345, auth_date=None, tamper=False):
        values = {
            "auth_date": str(self.now if auth_date is None else auth_date),
            "user": json.dumps({"id": user_id, "first_name": "Тест", "last_name": "Пользователь",
                                "username": "test_user", "photo_url": "https://t.me/i/userpic/320/test.jpg"},
                               ensure_ascii=False, separators=(",", ":")),
        }
        check = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
        secret = hmac.new(b"WebAppData", self.token.encode(), hashlib.sha256).digest()
        signature = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        if tamper:
            signature = "0" * 64
        return urlencode({**values, "hash": signature})

    def test_first_login_creates_profile(self):
        response = self.client.post("/auth/telegram", json={"initData": self.init_data()})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["next"], "/city")
        with self.app.app_context():
            from flask import g
            db = __import__("sqlite3").connect(self.db_path)
            row = db.execute("SELECT telegram_id,telegram_username,name FROM users").fetchone()
            db.close()
        self.assertEqual(row, (12345, "test_user", "Тест Пользователь"))
        self.assertEqual(self.client.get("/profile").status_code, 200)

    def test_same_telegram_id_reuses_profile(self):
        self.client.post("/auth/telegram", json={"initData": self.init_data()})
        self.client.post("/auth/telegram", json={"initData": self.init_data()})
        import sqlite3
        db = sqlite3.connect(self.db_path)
        count = db.execute("SELECT COUNT(*) FROM users WHERE telegram_id=12345").fetchone()[0]
        db.close()
        self.assertEqual(count, 1)

    def test_invalid_signature_is_rejected(self):
        response = self.client.post("/auth/telegram", json={"initData": self.init_data(tamper=True)})
        self.assertEqual(response.status_code, 401)

    def test_expired_init_data_is_rejected(self):
        response = self.client.post("/auth/telegram", json={"initData": self.init_data(auth_date=self.now - 90000)})
        self.assertEqual(response.status_code, 401)

    def test_old_sqlite_user_is_preserved_during_migration(self):
        import sqlite3
        legacy_path = os.path.join(self.temp.name, "legacy.db")
        db = sqlite3.connect(legacy_path)
        db.execute("CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, "
                   "name TEXT NOT NULL, password_hash TEXT NOT NULL, rating REAL NOT NULL DEFAULT 10.0, "
                   "city_id INTEGER, created_at TEXT NOT NULL)")
        db.execute("INSERT INTO users(email,name,password_hash,created_at) VALUES(?,?,?,?)",
                   ("old@example.invalid", "Старый профиль", "hash", "2025-01-01"))
        db.commit()
        db.close()
        legacy_app = create_app(legacy_path, log=False, clock=lambda: self.now, auto_import=False)
        legacy_app.config.update(TESTING=True)
        db = sqlite3.connect(legacy_path)
        row = db.execute("SELECT name,telegram_id FROM users WHERE id=1").fetchone()
        db.close()
        self.assertEqual(row, ("Старый профиль", None))


if __name__ == "__main__":
    unittest.main(verbosity=2)
