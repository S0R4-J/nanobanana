import logging
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from sqlalchemy import select
from database.db import async_session
from database.models import User

logger = logging.getLogger(__name__)


class AuthMiddleware(BaseMiddleware):
    """Автоматически создаёт пользователя при первом контакте с ботом."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        # Определяем from_user
        user_tg = None
        if isinstance(event, Message) and event.from_user:
            user_tg = event.from_user
        elif isinstance(event, CallbackQuery) and event.from_user:
            user_tg = event.from_user

        if user_tg:
            async with async_session() as session:
                result = await session.execute(
                    select(User).where(User.telegram_id == user_tg.id)
                )
                db_user = result.scalar_one_or_none()

                if not db_user:
                    db_user = User(
                        telegram_id=user_tg.id,
                        username=user_tg.username,
                        first_name=user_tg.first_name,
                    )
                    session.add(db_user)
                    await session.commit()
                    await session.refresh(db_user)
                    logger.info(f"New user registered: {user_tg.id}")
                else:
                    # Обновляем имя/username
                    db_user.username = user_tg.username
                    db_user.first_name = user_tg.first_name
                    await session.commit()

                data["db_user"] = db_user
                data["db_session"] = session

                return await handler(event, data)

        return await handler(event, data)
