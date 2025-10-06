from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
import re


class UserNotification(BaseModel):
    name: str
    message: str
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    telegram_id: Optional[str] = None

    @field_validator('name')
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError('Имя не может быть пустым')
        if len(v) > 100:
            raise ValueError('Имя слишком длинное')
        return v.strip()

    @field_validator('message')
    @classmethod
    def validate_message(cls, v):
        if not v or not v.strip():
            raise ValueError('Сообщение не может быть пустым')
        if len(v) > 4000:
            raise ValueError('Сообщение слишком длинное')
        return v.strip()

    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if v is None:
            return v

        # Убираем все нецифровые символы кроме +
        cleaned_phone = re.sub(r'[^\d+]', '', v)

        # Проверяем российские номера
        if cleaned_phone.startswith('+7'):
            if len(cleaned_phone) != 12:
                raise ValueError('Неверный формат российского номера')
        elif cleaned_phone.startswith('7'):
            if len(cleaned_phone) != 11:
                raise ValueError('Неверный формат российского номера')
            cleaned_phone = '+7' + cleaned_phone[1:]
        elif cleaned_phone.startswith('8'):
            if len(cleaned_phone) != 11:
                raise ValueError('Неверный формат российского номера')
            cleaned_phone = '+7' + cleaned_phone[1:]
        else:
            raise ValueError('Поддерживаются только российские номера телефонов')

        return cleaned_phone

    @field_validator('telegram_id')
    @classmethod
    def validate_telegram_id(cls, v):
        if v is None:
            return v

        # Telegram ID может быть числовым ID или username
        if v.startswith('@'):
            if len(v) < 5:
                raise ValueError('Неверный формат Telegram username')
            if not re.match(r'^@[a-zA-Z0-9_]{5,32}$', v):
                raise ValueError('Неверный формат Telegram username')
        else:
            # Проверяем что это число (user ID)
            try:
                int(v)
            except ValueError:
                raise ValueError('Telegram ID должен быть числом или username начинающимся с @')

        return v

    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        if v is None:
            return v
        if '@' not in v or '.' not in v.split('@')[-1]:
            raise ValueError('Неверный формат email')
        return v

    @classmethod
    def validate_at_least_one_channel(cls, values):
        if not any([values.get('email'), values.get('phone'), values.get('telegram_id')]):
            raise ValueError('Должен быть указан хотя бы один канал связи')
        return values
