import logging
from aiogram import Router, F
from aiogram.types import (
    CallbackQuery, Message, LabeledPrice,
    PreCheckoutQuery, ContentType
)
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User
from services.payment_service import process_pack_payment, process_premium_payment
from config import PRICES, PREMIUM_PRICES
from keyboards.inline import buy_packs_keyboard, buy_premium_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()


@router.callback_query(F.data == "buy_packs")
async def show_packs(callback: CallbackQuery, db_user: User, **kwargs):
    text = (
        "💎 <b>Купить генерации</b>\n\n"
        "Выберите пакет генераций для покупки за Telegram Stars:\n\n"
    )
    for key, pack in PRICES.items():
        text += f"• {pack['label']}\n"

    await callback.message.edit_text(
        text,
        reply_markup=buy_packs_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "buy_premium")
async def show_premium(callback: CallbackQuery, db_user: User, **kwargs):
    text = (
        "🌟 <b>Premium подписка</b>\n\n"
        "С Premium вы получаете <b>безлимитные генерации</b>!\n\n"
    )
    for key, plan in PREMIUM_PRICES.items():
        text += f"• {plan['label']}\n"

    text += "\n✨ <i>При продлении дни добавляются к текущей подписке</i>"

    await callback.message.edit_text(
        text,
        reply_markup=buy_premium_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("pay_"))
async def create_invoice(callback: CallbackQuery, db_user: User, **kwargs):
    payload_key = callback.data[4:]  # убираем "pay_"

    # Определяем, пакет это или Premium
    if payload_key in PRICES:
        pack = PRICES[payload_key]
        title = f"🎨 {pack['label']}"
        description = f"Покупка {pack['generations']} генераций изображений"
        amount = pack["stars"]
    elif payload_key in PREMIUM_PRICES:
        plan = PREMIUM_PRICES[payload_key]
        title = f"🌟 {plan['label']}"
        description = f"Premium подписка на {plan['days']} дней — безлимитные генерации"
        amount = plan["stars"]
    else:
        await callback.answer("❌ Неизвестный тариф", show_alert=True)
        return

    # Отправляем инвойс через Telegram Stars
    await callback.message.answer_invoice(
        title=title,
        description=description,
        payload=payload_key,
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=title, amount=amount)],
    )
    await callback.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery, **kwargs):
    """Подтверждаем возможность оплаты."""
    await query.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(message: Message, db_user: User, db_session: AsyncSession, **kwargs):
    """Обрабатываем успешную оплату."""
    payment = message.successful_payment
    payload = payment.invoice_payload
    payment_id = payment.telegram_payment_charge_id

    logger.info(f"Payment from {db_user.telegram_id}: {payload}, charge_id={payment_id}")

    try:
        if payload in PRICES:
            gens = await process_pack_payment(db_session, db_user, payload, payment_id)
            await message.answer(
                f"✅ <b>Оплата прошла успешно!</b>\n\n"
                f"➕ Добавлено <b>{gens}</b> генераций\n"
                f"💰 Ваш баланс: <b>{db_user.balance}</b>",
                reply_markup=main_menu_keyboard(),
                parse_mode="HTML",
            )
        elif payload in PREMIUM_PRICES:
            days = await process_premium_payment(db_session, db_user, payload, payment_id)
            until = db_user.premium_until.strftime("%d.%m.%Y %H:%M") if db_user.premium_until else "—"
            await message.answer(
                f"✅ <b>Premium активирован!</b>\n\n"
                f"🌟 Безлимитные генерации на <b>{days}</b> дней\n"
                f"📅 Действует до: <b>{until}</b>",
                reply_markup=main_menu_keyboard(),
                parse_mode="HTML",
            )
        else:
            await message.answer("⚠️ Оплата получена, но тариф не распознан. Обратитесь в поддержку.")
    except Exception as e:
        logger.error(f"Payment processing error: {e}")
        await message.answer("⚠️ Ошибка обработки платежа. Обратитесь к администратору.")
