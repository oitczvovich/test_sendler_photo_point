Тестовое задание для компании Photo Point
```Техническое задание: Система уведомлений
Задача:
Создать сервис для отправки уведомлений пользователям.
Требования
Пользователь может получать уведомления через:
- Email
- SMS
- Telegram
Нужно обеспечить надежную доставку - если один способ не сработал, попробовать другой.
Время: до 2 дней
```

Стек: Python 3.12, FastApi


# Notification Service

Сервис для отправки уведомлений через multiple каналы (email, SMS, Telegram) с гарантированной доставкой и повторными попытками.

## 🛠 Технологии

- **FastAPI** - современный асинхронный веб-фреймворк
- **Pydantic** - валидация данных и настройки
- **AIOSMTP** - асинхронная отправка email
- **SMS Aero API** - сервис для отправки SMS
- **Telegram Bot API** - отправка сообщений в Telegram
- **Uvicorn** - ASGI сервер
- **uv** - менеджер зависимостей и виртуальных окружений
- **MailHog** - тестовый SMTP сервер для разработки

## 📦 Установка и запуск

### Предварительные требования

- Python 3.12+
- [uv](https://github.com/astral-sh/uv)

### Установка зависимостей

```bash
# Клонирование репозитория
git clone <repository-url>
cd notification-service

# Установка зависимостей через uv
uv sync
```

### Настройка окружения

Создайте файл `.env` в корне проекта:

```env
DEBUG=true

# Настройки Email
MAIL_HOST=localhost
MAIL_PORT=1025
MAIL_LOGIN=
MAIL_PASSWORD=
MAIL_STARTTLS=false
MAIL_SSL_TLS=false
MAIL_SUBJECTS="Уведомление от сервиса"

# Настройки SMS Aero
SMS_AERO_EMAIL=your_email@smsaero.ru
SMS_AERO_API_KEY=your_api_key
SMS_AERO_SIGNATURE=YourSignature
SMS_AERO_TEST_MODE=true

# Настройки Telegram
TELEGRAM_BOT_TOKEN=your_bot_token

# Настройки повторных попыток
MAX_ATTEMPTS=3
RETRY_DELAY=1
```

### Запуск MailHog для тестирования email

```bash
# с помощью Docker
docker run -d -p 1025:1025 -p 8025:8025 mailhog/mailhog
```

MailHog будет доступен:
- **SMTP сервер**: `localhost:1025`
- **Web интерфейс**: http://localhost:8025

### Запуск приложения

```bash
# Перейтив в директория app 
cd app
```

```bash
# Активация виртуального окружения и запуск
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Или напрямую через uv
uv run --with uvicorn uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Приложение будет доступно по адресу: http://localhost:8000
Так же можно воспользоваться: http://localhost:8000/docs 

## 📚 API Endpoints

### 1. Отправка уведомления

**POST** `/notify`

Параметры (query parameters):
- `name` (обязательный) - имя пользователя
- `message` (обязательный) - текст сообщения
- `email` (опциональный) - email адрес
- `phone` (опциональный) - номер телефона
- `telegram_id` (опциональный) - Telegram ID

Для отправки сообщений через Телеграм возможно только после взаимодействия через бота. 

**Пример запроса:**
```bash
curl -X POST "http://localhost:8000/notify?name=John&message=Test%20notification&email=test@example.com&phone=+79123456789&telegram_id=312001246"
```

**Успешный ответ:**
```json
{
  "status": "success",
  "message": "Уведомление успешно доставлено",
  "user": "John",
  "successful_channels": ["email", "telegram"],
  "details": {
    "email": {
      "sent": true,
      "attempts": [
        {
          "attempt": 1,
          "success": true,
          "address": "test@example.com"
        }
      ],
      "error": null
    },
    "sms": {
      "sent": false,
      "attempts": [],
      "error": null
    },
    "telegram": {
      "sent": true,
      "attempts": [
        {
          "attempt": 1,
          "success": true,
          "address": "312001246"
        }
      ],
      "error": null
    }
  }
}
```

### 2. Проверка здоровья сервиса

**GET** `/health`

```bash
curl http://localhost:8000/health
```

**Ответ:**
```json
{
  "status": "healthy",
  "service": "notification"
}
```

### 3. Корневой эндпоинт

**GET** `/`

```bash
curl http://localhost:8000/
```

**Ответ:**
```json
{
  "message": "Notification Service API with Reliable Delivery"
}
```

## 🔧 Конфигурация каналов

### Email
- Использует SMTP протокол
- Поддерживает TLS/SSL
- Автоматические повторные попытки при ошибках
- Для тестирования использует MailHog

### SMS
- Интеграция с SMS Aero API
- Поддержка российских номеров телефонов
- Автоматическая нормализация номеров
- Тестовый режим доступен

### Telegram
- Отправка через Telegram Bot API
- Поддерживает как user ID, так и username
- HTML разметка сообщений
- Токен бота настраивается через переменные окружения

## 🚀 Особенности

- **Гарантированная доставка**: Повторные попытки при неудачных отправках
- **Асинхронность**: Все операции выполняются асинхронно
- **Валидация данных**: Строгая валидация входных параметров
- **Логирование**: Детальное логирование всех операций
- **CORS поддержка**: Готова для интеграции с фронтендом
- **Health checks**: Мониторинг работоспособности сервиса

## 📋 Форматы данных

### Телефонные номера
- Российские номера: `+79123456789`, `89123456789`, `79123456789`
- Автоматическая нормализация в формат SMS Aero

### Telegram ID
- Числовой ID: `123456789`

### Email
- Стандартный email формат

## 🔍 Детали реализации

Сервис пытается доставить сообщение через все доступные каналы параллельно. Если хотя бы один канал успешно доставил сообщение, запрос считается успешным. Для каждого канала выполняется до 3 попыток с задержкой между ними.

Логи сохраняются в файл `logs/debug.log` в режиме DEBUG.


Отлично! Тестовый бот `@Carlic_nose_bot` - это хорошее решение для демонстрации работы. Давайте обновим README с конкретными инструкциями для тестирования Telegram уведомлений.


## 🧪 Тестирование Telegram уведомлений

### Предварительные шаги:

1. **Начать диалог с тестовым ботом:**
   - Найдите в Telegram бота `@Carlic_nose_bot`
   - Нажмите "START" или отправьте любое сообщение боту

2. **Получить свой Telegram ID:**
   - После начала диалога с ботом, ваш Telegram ID будет автоматически определен
   - Или используйте бота `@userinfobot` для получения своего ID

### Инструкция:

1. **Запустите сервис:**
   ```bash
   uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

2. **Начните диалог с ботом:**
   - Найдите `@Carlic_nose_bot` в Telegram
   - Отправьте любое сообщение

3. **Получите свой Telegram ID:**
   Получить свой ID @userinfobot

4. **Отправка запроса для проверки Telegram**
   Отправить свой ID в запросе
  ```bash
    curl -X POST "http://localhost:8000/notify?name=John&message=Test TELEGRAM%20notification&email=telegram_id=ВАШ_TELEGRAM_ID"
```


### Пример корректного .env для тестирования:

```env
TELEGRAM_BOT_TOKEN=your_actual_bot_token_here
DEBUG=true
```

**Важно**: Для работы бота `@Carlic_nose_bot` нужно получить реальный токен бота от @BotFather и указать его в настройках.

----------
Автор:<br>
Владимир Скалацкий<br>
📞 +7 (903) 143-03-29<br>
✉️ skalackii@yandex.ru<br>
🔗 GitHub: https://github.com/oitczvovich<br>
✍️ Telegram: @OitcZvovich<br>




