import asyncio
from typing import Dict, Any, List
from models.user import UserNotification
from services.logger_config import logger

try:
    from services.send_email import email_services
    from services.send_telegram import telegram_service
    from services.send_sms import sms_service
except ImportError as e:
    logger.error(f"Ошибка импорта сервисов: {e}")
    # Создаем заглушки для случаев когда сервисы не доступны

    class StubService:
        async def send_email(self, address, message):
            logger.error("Email service not available")
            return False

        async def send_telegram(self, address, message):
            logger.error("Telegram service not available")
            return False

        async def send_sms(self, address, message):
            logger.error("SMS service not available")
            return {"success": False, "error": "Service not available"}

    email_services = StubService()
    telegram_service = StubService()
    sms_service = StubService()


class Senders:
    def __init__(self):
        self.max_attempts = 3
        self.retry_delay = 1
        self.results = {
            'email': {'sent': False, 'attempts': [], 'error': None},
            'sms': {'sent': False, 'attempts': [], 'error': None},
            'telegram': {'sent': False, 'attempts': [], 'error': None}
        }

    async def sendler(self, user_notification: UserNotification) -> Dict[str, Any]:
        """
        Отправляет сообщение по всем доступным каналам с повторными попытками
        """
        logger.info(f"Начало отправки сообщения для пользователя {user_notification.name}")

        # Определяем порядок каналов для надежной доставки
        channels_to_try = self._get_channels_order(user_notification)

        if not channels_to_try:
            return {
                'success': False,
                'error': 'Нет доступных каналов для отправки',
                'user': user_notification.name,
                'successful_channels': [],
                'failed_channels': [],
                'details': self.results
            }

        # Пробуем каналы по порядку, пока один не сработает
        for channel_name in channels_to_try:
            success = await self._try_channel_with_retries(
                channel_name, user_notification
            )

            if success:
                logger.info(f"Сообщение успешно доставлено через {channel_name}")
                break  # Прерываем если доставлено

        # Формируем итоговый результат
        return self._format_final_result(user_notification)

    def _get_channels_order(self, user_notification: UserNotification) -> List[str]:
        """Определяет порядок каналов для отправки"""
        available_channels = []

        if user_notification.email:
            available_channels.append('email')
        if user_notification.phone:
            available_channels.append('sms')
        if user_notification.telegram_id:
            available_channels.append('telegram')

        return available_channels

    async def _try_channel_with_retries(self, channel_name: str, user_notification: UserNotification) -> bool:
        """Пытается отправить через канал с повторными попытками"""
        address = self._get_channel_address(channel_name, user_notification)
        message = user_notification.message

        logger.info(f"Попытка отправки через {channel_name} на {address}")

        for attempt in range(1, self.max_attempts + 1):
            try:
                success = await self._send_single_attempt(channel_name, address, message)

                # Записываем результат попытки
                self.results[channel_name]['attempts'].append({
                    'attempt': attempt,
                    'success': success,
                    'address': address
                })

                if success:
                    self.results[channel_name]['sent'] = True
                    logger.info(f"Канал {channel_name}: успешно на попытке {attempt}")
                    return True
                else:
                    logger.warning(f"Канал {channel_name}: неудача на попытке {attempt}")

                    # Если это не последняя попытка - ждем перед следующей
                    if attempt < self.max_attempts:
                        await asyncio.sleep(self.retry_delay)

            except Exception as e:
                error_msg = f"Ошибка в канале {channel_name} на попытке {attempt}: {str(e)}"
                self.results[channel_name]['attempts'].append({
                    'attempt': attempt,
                    'success': False,
                    'address': address,
                    'error': str(e)
                })
                logger.error(error_msg)

                if attempt < self.max_attempts:
                    await asyncio.sleep(self.retry_delay)

        # Если все попытки не удались
        self.results[channel_name]['error'] = f"Все {self.max_attempts} попытки не удались"
        logger.error(f"Канал {channel_name}: все попытки не удались")
        return False

    async def _send_single_attempt(self, channel_name: str, address: str, message: str) -> bool:
        """Одна попытка отправки через конкретный канал"""
        if channel_name == 'email':
            return await email_services.send_email(address, message)
        elif channel_name == 'sms':
            result = await sms_service.send_sms(address, message)
            return result.get('success', False)
        elif channel_name == 'telegram':
            return await telegram_service.send_telegram(address, message)
        else:
            raise ValueError(f"Неизвестный канал: {channel_name}")

    def _get_channel_address(self, channel_name: str, user_notification: UserNotification) -> str:
        """Получает адрес для указанного канала"""
        if channel_name == 'email':
            return user_notification.email
        elif channel_name == 'sms':
            return user_notification.phone
        elif channel_name == 'telegram':
            return user_notification.telegram_id
        else:
            raise ValueError(f"Неизвестный канал: {channel_name}")

    def _format_final_result(self, user_notification: UserNotification) -> Dict[str, Any]:
        """Формирует итоговый результат отправки"""
        successful_channels = []
        failed_channels = []

        for channel_name, result in self.results.items():
            if result['sent']:
                successful_channels.append(channel_name)
            elif result['attempts']:  # Если были попытки, но не удалось
                failed_channels.append(channel_name)

        # Определяем общий статус
        overall_success = len(successful_channels) > 0

        return {
            'user': user_notification.name,
            'message': user_notification.message,
            'success': overall_success,
            'successful_channels': successful_channels,
            'failed_channels': failed_channels,
            'details': self.results,
            'message_sent': overall_success
        }
