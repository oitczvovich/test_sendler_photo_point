import asyncio
import aiohttp
from core.settings import settings
from services.logger_config import logger


class TelegramService():
    def __init__(self):
        self.bot_token = settings.TELEGRAM_BOT_TOKEN
        self.max_retries = getattr(settings, 'MAX_ATTEMPTS', 3)
        self.retry_delay = getattr(settings, 'RETRY_DELAY', 1)
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"

        logger.info(f"TelegramService initialized with token: {'***' + self.bot_token[-4:] if self.bot_token else 'None'}")  # noqa: E501

    async def send_telegram(self, address: str, message: str) -> bool:
        """Отправка сообщения в Telegram с повторными попытками"""
        for attempt in range(1, self.max_retries + 1):
            try:
                success = await self._send_single_telegram(address, message, attempt)
                if success:
                    return True

                if attempt < self.max_retries:
                    logger.info(f"Повторная попытка отправки Telegram через {self.retry_delay} сек...")
                    await asyncio.sleep(self.retry_delay)

            except Exception as e:
                logger.error(f"Неизвестная ошибка Telegram на попытке {attempt}: {str(e)}")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)

        logger.error(f"Все {self.max_retries} попытки отправки Telegram не удались")
        return False

    async def _send_single_telegram(self, address: str, message: str, attempt: int) -> bool:
        """Одна попытка отправки Telegram через Bot API"""
        # Если токен не указан, используем заглушку для разработки
        if not self.bot_token:
            logger.info(f"Telegram заглушка для {address} (попытка {attempt}): {message}")
            return True

        try:
            # Отправка через Telegram Bot API
            url = f"{self.base_url}/sendMessage"
            payload = {
                'chat_id': address,
                'text': message,
                'parse_mode': 'HTML'
            }

            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=10) as response:
                    if response.status == 200:
                        logger.info(f"Telegram сообщение отправлено на {address} (попытка {attempt})")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Ошибка Telegram API для {address} (попытка {attempt}): {response.status} - {error_text}")  # noqa: E501
                        return False

        except asyncio.TimeoutError:
            logger.error(f"Таймаут отправки Telegram на {address} (попытка {attempt})")
            return False
        except aiohttp.ClientError as e:
            logger.error(f"Ошибка сети Telegram для {address} (попытка {attempt}): {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Неизвестная ошибка Telegram для {address} (попытка {attempt}): {str(e)}")
            return False

    async def get_bot_info(self) -> dict:
        """Получение информации о боте"""
        if not self.bot_token:
            return {"success": False, "error": "Telegram bot token not configured"}

        try:
            url = f"{self.base_url}/getMe"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=5) as response:
                    if response.status == 200:
                        data = await response.json()
                        return {"success": True, "data": data}
                    else:
                        error_text = await response.text()
                        return {"success": False, "error": f"HTTP {response.status}: {error_text}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def test_connection(self) -> bool:
        """Тестирование подключения к Telegram API"""
        result = await self.get_bot_info()
        return result["success"]


telegram_service = TelegramService()
