import logging
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Payment
from config import PRICES, PREMIUM_PRICES

logger = logging.getLogger(__name__)


async def process_pack_payment(
    session: AsyncSession,
    user: User,
    pack_key: str,
    telegram_payment_id: str
) -> int:
    """Обрабатывает покупку пакета генераций. Возвращает кол-во добавленных."""
    pack = PRICES.get(pack_key)
    if not pack:
        raise ValueError(f"Unknown pack: {pack_key}")

    generations = pack["generations"]
    stars = pack["stars"]

    user.balance += generations
    user.total_spent_stars += stars

    payment = Payment(
        user_id=user.id,
        amount_stars=stars,
        payment_type=pack_key,
        generations_added=generations,
        telegram_payment_id=telegram_payment_id,
    )
    session.add(payment)
    await session.commit()

    logger.info(f"User {user.telegram_id} bought {pack_key}: +{generations} gens")
    return generations


async def process_premium_payment(
    session: AsyncSession,
    user: User,
    premium_key: str,
    telegram_payment_id: str
) -> int:
    """Обрабатывает покупку Premium. Возвращает кол-во дней."""
    plan = PREMIUM_PRICES.get(premium_key)
    if not plan:
        raise ValueError(f"Unknown premium plan: {premium_key}")

    days = plan["days"]
    stars = plan["stars"]

    # Если Premium уже активен — продлеваем
    now = datetime.utcnow()
    if user.premium_active and user.premium_until:
        start = user.premium_until
    else:
        start = now

    user.is_premium = True
    user.premium_until = start + timedelta(days=days)
    user.total_spent_stars += stars

    payment = Payment(
        user_id=user.id,
        amount_stars=stars,
        payment_type=premium_key,
        generations_added=0,
        telegram_payment_id=telegram_payment_id,
    )
    session.add(payment)
    await session.commit()

    logger.info(f"User {user.telegram_id} bought {premium_key}: +{days} days premium")
    return days


async def check_generation_access(session: AsyncSession, user: User) -> tuple[bool, str]:
    """
    Проверяет может ли пользователь генерировать.
    Returns: (can_generate, reason)
    """
    from config import FREE_DAILY_LIMIT, ADMIN_ID
    
    # Админ — безлимит
    if user.telegram_id == ADMIN_ID:
        return True, "premium"
    
    if user.is_banned:
        return False, "❌ Ваш аккаунт заблокирован."

    # Premium — безлимит
    if user.premium_active:
        return True, "premium"

    # Есть баланс
    if user.balance > 0:
        return True, "balance"

    # Проверяем бесплатный лимит на сегодня
    from database.models import Generation
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    
    result = await session.execute(
        select(Generation)
        .where(Generation.user_id == user.id)
        .where(Generation.created_at >= today_start)
    )
    today_count = len(result.scalars().all())

    if today_count < FREE_DAILY_LIMIT:
        return True, "free"

    return False, (
        f"❌ Лимит бесплатных генераций исчерпан ({FREE_DAILY_LIMIT}/день).\n\n"
        "💎 Купите генерации или оформите Premium!"
    )
