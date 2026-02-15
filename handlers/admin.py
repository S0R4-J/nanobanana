import logging
from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from database.db import async_session
from database.models import User, Generation, Payment
from config import ADMIN_ID, WEBAPP_URL
from keyboards.inline import admin_keyboard, main_menu_keyboard, cancel_keyboard

logger = logging.getLogger(__name__)
router = Router()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


class AdminStates(StatesGroup):
    broadcast_text = State()
    give_balance_user_id = State()
    give_balance_amount = State()


# ── /admin ────────────────────────────────────────────────────
@router.message(Command("admin"))
async def cmd_admin(message: Message, db_user: User, **kwargs):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Доступ запрещён.")
        return

    await message.answer(
        "🛠 <b>Админ-панель NanoBanano</b>\n\n"
        "Выберите действие:",
        reply_markup=admin_keyboard(WEBAPP_URL),
        parse_mode="HTML",
    )


# ── Статистика ────────────────────────────────────────────────
@router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery, db_session: AsyncSession, **kwargs):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return

    async with async_session() as session:
        # Общее число пользователей
        users_count = (await session.execute(
            select(func.count(User.id))
        )).scalar() or 0

        # Premium пользователей
        premium_count = (await session.execute(
            select(func.count(User.id)).where(User.is_premium == True)
        )).scalar() or 0

        # Всего генераций
        gen_count = (await session.execute(
            select(func.count(Generation.id))
        )).scalar() or 0

        # Доход в звёздах
        total_stars = (await session.execute(
            select(func.sum(Payment.amount_stars))
        )).scalar() or 0

        # Платежей
        payments_count = (await session.execute(
            select(func.count(Payment.id))
        )).scalar() or 0

    text = (
        "📊 <b>Статистика</b>\n\n"
        f"👥 Пользователей: <b>{users_count}</b>\n"
        f"🌟 Premium: <b>{premium_count}</b>\n"
        f"🎨 Генераций: <b>{gen_count}</b>\n"
        f"💰 Доход: <b>{total_stars} ⭐</b>\n"
        f"🧾 Платежей: <b>{payments_count}</b>\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=admin_keyboard(WEBAPP_URL),
        parse_mode="HTML",
    )
    await callback.answer()


# ── Список пользователей ──────────────────────────────────────
@router.callback_query(F.data == "admin_users")
async def admin_users(callback: CallbackQuery, **kwargs):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return

    async with async_session() as session:
        result = await session.execute(
            select(User).order_by(User.created_at.desc()).limit(20)
        )
        users = result.scalars().all()

    if not users:
        await callback.message.edit_text(
            "👥 Пользователей пока нет.",
            reply_markup=admin_keyboard(WEBAPP_URL),
        )
        await callback.answer()
        return

    text = "👥 <b>Последние 20 пользователей:</b>\n\n"
    for u in users:
        prem = "🌟" if u.premium_active else ""
        text += (
            f"• <code>{u.telegram_id}</code> — {u.display_name} "
            f"| 💰{u.balance} | 🎨{u.total_generations} {prem}\n"
        )

    await callback.message.edit_text(
        text,
        reply_markup=admin_keyboard(WEBAPP_URL),
        parse_mode="HTML",
    )
    await callback.answer()


# ── Рассылка ──────────────────────────────────────────────────
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext, **kwargs):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "📨 <b>Рассылка</b>\n\n"
        "Отправьте текст сообщения для рассылки всем пользователям.\n"
        "Или нажмите «Отмена».",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.broadcast_text)
    await callback.answer()


@router.message(AdminStates.broadcast_text)
async def admin_broadcast_send(message: Message, state: FSMContext, bot: Bot, **kwargs):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    if message.text == "/cancel":
        await message.answer("❌ Рассылка отменена.", reply_markup=admin_keyboard(WEBAPP_URL))
        await state.clear()
        return

    broadcast_text = message.text
    await state.clear()

    async with async_session() as session:
        result = await session.execute(select(User.telegram_id))
        user_ids = [row[0] for row in result.all()]

    sent = 0
    failed = 0
    status = await message.answer(f"📨 Рассылка... 0/{len(user_ids)}")

    for uid in user_ids:
        try:
            await bot.send_message(uid, broadcast_text, parse_mode="HTML")
            sent += 1
        except Exception:
            failed += 1

        if (sent + failed) % 10 == 0:
            try:
                await status.edit_text(f"📨 Рассылка... {sent + failed}/{len(user_ids)}")
            except Exception:
                pass

    await status.edit_text(
        f"✅ <b>Рассылка завершена!</b>\n\n"
        f"📩 Доставлено: {sent}\n"
        f"❌ Ошибки: {failed}",
        reply_markup=admin_keyboard(WEBAPP_URL),
        parse_mode="HTML",
    )


# ── Выдача баланса ────────────────────────────────────────────
@router.callback_query(F.data == "admin_give_balance")
async def admin_give_balance_start(callback: CallbackQuery, state: FSMContext, **kwargs):
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Нет доступа", show_alert=True)
        return

    await callback.message.edit_text(
        "💰 <b>Выдать баланс</b>\n\n"
        "Отправьте Telegram ID пользователя.\n"
        "Или нажмите «Отмена».",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.give_balance_user_id)
    await callback.answer()


@router.message(AdminStates.give_balance_user_id)
async def admin_give_balance_user(message: Message, state: FSMContext, **kwargs):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    if message.text == "/cancel":
        await message.answer("❌ Отменено.", reply_markup=admin_keyboard(WEBAPP_URL))
        await state.clear()
        return

    try:
        user_id = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Введите числовой Telegram ID.")
        return

    await state.update_data(target_user_id=user_id)
    await message.answer(
        f"Пользователь: <code>{user_id}</code>\n\n"
        "Сколько генераций выдать? (число, можно отрицательное для снятия)",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML",
    )
    await state.set_state(AdminStates.give_balance_amount)


@router.message(AdminStates.give_balance_amount)
async def admin_give_balance_amount(message: Message, state: FSMContext, **kwargs):
    if not is_admin(message.from_user.id):
        await state.clear()
        return

    if message.text == "/cancel":
        await message.answer("❌ Отменено.", reply_markup=admin_keyboard(WEBAPP_URL))
        await state.clear()
        return

    try:
        amount = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Введите число.")
        return

    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    await state.clear()

    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == target_user_id)
        )
        target_user = result.scalar_one_or_none()

        if not target_user:
            await message.answer(
                f"❌ Пользователь {target_user_id} не найден.",
                reply_markup=admin_keyboard(WEBAPP_URL),
            )
            return

        target_user.balance += amount
        if target_user.balance < 0:
            target_user.balance = 0
        await session.commit()

        await message.answer(
            f"✅ Баланс пользователя <code>{target_user_id}</code> изменён.\n"
            f"➕ {amount:+d} генераций\n"
            f"💰 Новый баланс: <b>{target_user.balance}</b>",
            reply_markup=admin_keyboard(WEBAPP_URL),
            parse_mode="HTML",
        )
