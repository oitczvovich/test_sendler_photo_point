from typing import Optional, Dict, Any
import asyncio
from smsaero import SmsAero, SmsAeroException, SmsAeroNoMoneyException
from core.settings import settings
from services.logger_config import logger


class SMSService:
    """Сервис для отправки SMS через SMS Aero с повторными попытками"""

    def __init__(self):
        self.email = settings.SMS_AERO_EMAIL
        self.api_key = settings.SMS_AERO_API_KEY
        self.signature = settings.SMS_AERO_SIGNATURE
        self.test_mode = settings.SMS_AERO_TEST_MODE
        self.timeout = settings.SMS_AERO_TIMEOUT
        self.max_retries = settings.MAX_ATTEMPTS
        self.retry_delay = settings.RETRY_DELAY

    async def _get_client(self, timeout: Optional[int] = None) -> SmsAero:
        """Создание клиента SMS Aero"""
        client_params = {
            "email": self.email,
            "api_key": self.api_key,
            "signature": self.signature,
            "test_mode": self.test_mode
        }

        if timeout is not None:
            client_params["timeout"] = timeout

        return SmsAero(**client_params)

    async def send_sms(self, phone: str, message: str) -> Dict[str, Any]:
        """Отправка SMS с повторными попытками"""
        for attempt in range(1, self.max_retries + 1):
            try:
                result = await self._send_single_sms(phone, message, attempt)
                if result["success"]:
                    return result

                if attempt < self.max_retries:
                    logger.warning(f"Попытка {attempt} не удалась, повтор через {self.retry_delay} сек")
                    await asyncio.sleep(self.retry_delay)

            except Exception as e:
                logger.error(f"Неизвестная ошибка на попытке {attempt} для {phone}: {str(e)}")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)

        return {
            "success": False,
            "error": f"Все {self.max_retries} попытки отправки SMS не удались",
            "attempts": self.max_retries
        }

    async def _send_single_sms(self, phone: str, message: str, attempt: int) -> Dict[str, Any]:
        """Одна попытка отправки SMS"""
        try:
            normalized_phone = self._normalize_phone(phone)
            if not normalized_phone:
                return {
                    "success": False,
                    "error": f"Неверный формат номера: {phone}",
                    "attempt": attempt
                }

            async with await self._get_client(timeout=self.timeout) as api:
                result = await api.send_sms(
                    number=normalized_phone,
                    text=message
                )

                logger.info(f"SMS отправлено на {phone} (попытка {attempt}), ID: {result.get('id')}")
                return {
                    "success": True,
                    "message_id": result.get("id"),
                    "status": result.get("status"),
                    "attempt": attempt
                }

        except SmsAeroNoMoneyException as e:
            error_msg = "Недостаточно средств на счете SMS Aero"
            logger.error(f"{error_msg} (попытка {attempt}): {str(e)}")
            return {
                "success": False,
                "error": error_msg,
                "attempt": attempt
            }

        except SmsAeroException as e:
            error_msg = f"Ошибка SMS Aero: {str(e)}"
            logger.error(f"{error_msg} (попытка {attempt})")
            return {
                "success": False,
                "error": error_msg,
                "attempt": attempt
            }

        except Exception as e:
            error_msg = f"Неизвестная ошибка при отправке SMS: {str(e)}"
            logger.error(f"{error_msg} (попытка {attempt})")
            return {
                "success": False,
                "error": error_msg,
                "attempt": attempt
            }

    async def check_sms_status(self, message_id: int) -> Dict[str, Any]:
        """Проверка статуса SMS с повторными попытками"""
        for attempt in range(1, self.max_retries + 1):
            try:
                result = await self._check_single_status(message_id, attempt)
                if result["success"]:
                    return result

                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)

            except Exception as e:
                logger.error(f"Ошибка проверки статуса на попытке {attempt}: {str(e)}")
                if attempt < self.max_retries:
                    await asyncio.sleep(self.retry_delay)

        return {
            "success": False,
            "error": f"Все {self.max_retries} попытки проверки статуса не удались"
        }

    async def _check_single_status(self, message_id: int, attempt: int) -> Dict[str, Any]:
        """Одна попытка проверки статуса SMS"""
        try:
            async with await self._get_client() as api:
                result = await api.sms_status(message_id)
                return {
                    "success": True,
                    "message_id": message_id,
                    "status": result.get('status'),
                    "extend_status": result.get('extendStatus'),
                    "date_send": result.get('dateSend'),
                    "attempt": attempt
                }
        except SmsAeroException as e:
            error_msg = f"Ошибка при проверке статуса SMS: {str(e)}"
            logger.error(f"{error_msg} (попытка {attempt})")
            return {"success": False, "error": error_msg, "attempt": attempt}
        except Exception as e:
            error_msg = f"Неизвестная ошибка при проверке статуса: {str(e)}"
            logger.error(f"{error_msg} (попытка {attempt})")
            return {"success": False, "error": error_msg, "attempt": attempt}

    def _normalize_phone(self, phone: str) -> Optional[str]:
        """Нормализация номера телефона"""
        try:
            digits = ''.join(filter(str.isdigit, phone))

            if digits.startswith('8') and len(digits) == 11:
                return '7' + digits[1:]
            elif digits.startswith('7') and len(digits) == 11:
                return digits
            elif digits.startswith('+7') and len(digits) == 12:
                return digits[1:]
            else:
                return None

        except Exception as e:
            logger.error(f"Ошибка нормализации номера {phone}: {str(e)}")
            return None


sms_service = SMSService()
