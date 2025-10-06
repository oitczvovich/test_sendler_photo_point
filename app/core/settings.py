import os
from functools import cache
from pathlib import Path
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent
print("BASE_DIR", BASE_DIR)
if os.path.exists(str(BASE_DIR / ".env")):
    ENV_FILE = ".env"
else:
    ENV_FILE = ".env.example"


class Settings(BaseSettings):
    """Настройки проекта."""

    DEBUG: bool = False

    # Настройки отправки сообщений через электронную почту
    MAIL_HOST: str = "localhost"  # адрес почтового сервиса
    MAIL_PORT: int = 1025  # порт для подключения к почтовому сервису
    MAIL_LOGIN: str = ""  # логин для подключения к почтовому сервису
    MAIL_PASSWORD: str = ""  # пароль для подключения к почтовому сервису
    MAIL_STARTTLS: bool = False  # использовать STARTTLS или нет
    MAIL_SSL_TLS: bool = True  # использовать SSL/TLS или нет
    MAIL_SUBJECTS: str = 'Тестовое уведомление'

    SMS_AERO_EMAIL: str = ""
    SMS_AERO_API_KEY: str = ""
    SMS_AERO_SIGNATURE: str = ""
    SMS_AERO_TEST_MODE: bool = False
    SMS_AERO_TIMEOUT: int = 10

    MAX_ATTEMPTS: int = 3
    RETRY_DELAY: int = 1

    TELEGRAM_BOT_TOKEN: str = ""

    class Config:
        path = str(BASE_DIR / ".env")
        env_file = path


@cache
def get_settings():
    return Settings()


settings = get_settings()
