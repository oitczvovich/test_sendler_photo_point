import aiosmtplib

from email.message import EmailMessage
from core.settings import settings
from services.logger_config import logger


class EmailService():

    def __init__(self):
        self.hostname = settings.MAIL_HOST
        self.port = settings.MAIL_PORT
        self.username = settings.MAIL_LOGIN
        self.password = settings.MAIL_PASSWORD
        self.use_tls = settings.MAIL_STARTTLS

        logger.info(f"EmailService initialized: hostname={self.hostname}, port={self.port}, username={self.username}, use_tls={self.use_tls}")  # noqa: E501

    async def send_email(self, address: str, message: str, subject: str = None) -> bool:
        try:
            # Создаем сообщение
            email_msg = EmailMessage()
            email_msg['Subject'] = subject or settings.MAIL_SUBJECTS
            email_msg['From'] = self.username or "noreply@localhost"
            email_msg['To'] = address
            email_msg.set_content(message)

            # Подготавливаем параметры для SMTP
            smtp_kwargs = {
                'hostname': str(self.hostname),  # Явно преобразуем в строку
                'port': int(self.port),          # Явно преобразуем в число
                'use_tls': bool(self.use_tls),
                'timeout': 10
            }

            # Добавляем аутентификацию только если указаны логин и пароль
            if self.username and self.password:
                smtp_kwargs.update({
                    'username': str(self.username),
                    'password': str(self.password)
                })

            logger.debug(f"Отправка email на {address} через {self.hostname}:{self.port}")

            # Отправляем email
            await aiosmtplib.send(email_msg, **smtp_kwargs)

            logger.info(f"Email успешно отправлен на {address}")
            return True

        except aiosmtplib.SMTPConnectError as e:
            logger.error(f"Ошибка подключения к SMTP серверу {self.hostname}:{self.port} для {address}: {str(e)}")
            return False
        except aiosmtplib.SMTPAuthenticationError as e:
            logger.error(f"Ошибка аутентификации SMTP для {address}: {str(e)}")
            return False
        except aiosmtplib.SMTPException as e:
            logger.error(f"SMTP ошибка для {address}: {str(e)}")
            return False
        except Exception as e:
            logger.error(f"Неизвестная ошибка отправки email на {address}: {str(e)}", exc_info=True)
            return False

    async def test_connection(self) -> bool:
        """Тестирование подключения к SMTP серверу"""
        try:
            # Простая проверка подключения
            test_msg = EmailMessage()
            test_msg['Subject'] = 'Test Connection'
            test_msg['From'] = self.username or 'test@localhost'
            test_msg['To'] = 'test@example.com'
            test_msg.set_content('Test connection message')

            smtp_kwargs = {
                'hostname': str(self.hostname),
                'port': int(self.port),
                'use_tls': bool(self.use_tls),
                'timeout': 5
            }

            if self.username and self.password:
                smtp_kwargs.update({
                    'username': str(self.username),
                    'password': str(self.password)
                })

            await aiosmtplib.send(test_msg, **smtp_kwargs)
            logger.info(f"Тестовое подключение к {self.hostname}:{self.port} успешно")
            return True

        except Exception as e:
            logger.error(f"Ошибка тестового подключения к {self.hostname}:{self.port}: {str(e)}")
            return False


# Создаем глобальный экземпляр
email_services = EmailService()


# Функция для обратной совместимости
async def send_email(address: str, message: str) -> bool:
    return await email_services.send_email(address, message)
