import logging
import os
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Generation
from services.image_gen import generate_image, MODELS
from services.payment_service import check_generation_access
from keyboards.inline import (
    after_generation_keyboard, cancel_keyboard, main_menu_keyboard,
    buy_packs_keyboard, model_select_keyboard
)

logger = logging.getLogger(__name__)
router = Router()


class GenerateStates(StatesGroup):
    waiting_prompt = State()


@router.callback_query(F.data == "gen_start")
async def gen_start(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession, **kwargs):
    """Показать выбор модели."""
    # Проверяем доступ
    can_gen, reason = await check_generation_access(db_session, db_user)

    if not can_gen:
        # Пробуем edit, если не получится — отправим новое сообщение
        try:
            await callback.message.edit_text(
                reason,
                reply_markup=buy_packs_keyboard(),
                parse_mode="HTML",
            )
        except Exception:
            await callback.message.answer(
                reason,
                reply_markup=buy_packs_keyboard(),
                parse_mode="HTML",
            )
        await callback.answer()
        return

    # Показываем выбор модели
    try:
        await callback.message.edit_text(
            "🎨 <b>Выберите модель генерации</b>\n\n"
            "🍌 <b>NanoBanano</b> — быстрая генерация, хорошее качество\n"
            "🍌✨ <b>NanoBanano Pro</b> — максимальное качество и детализация",
            reply_markup=model_select_keyboard(),
            parse_mode="HTML",
        )
    except Exception:
        await callback.message.answer(
            "🎨 <b>Выберите модель генерации</b>\n\n"
            "🍌 <b>NanoBanano</b> — быстрая генерация, хорошее качество\n"
            "🍌✨ <b>NanoBanano Pro</b> — максимальное качество и детализация",
            reply_markup=model_select_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("model_"))
async def select_model(callback: CallbackQuery, state: FSMContext, db_user: User, db_session: AsyncSession, **kwargs):
    """Пользователь выбрал модель — показать промпт."""
    model_key = callback.data.replace("model_", "")  # "nano" или "pro"

    if model_key not in MODELS:
        await callback.answer("❌ Неизвестная модель", show_alert=True)
        return

    model = MODELS[model_key]
    await state.update_data(model_key=model_key)

    try:
        await callback.message.edit_text(
            f"🎨 <b>Опишите изображение</b>\n"
            f"📌 Модель: {model['name']}\n\n"
            "Отправьте текстовое описание того, что хотите увидеть.\n"
            "Чем подробнее описание — тем лучше результат!\n\n"
            "<i>Пример: Космический кот в скафандре на фоне галактики</i>",
            reply_markup=cancel_keyboard(),
            parse_mode="HTML",
        )
    except Exception:
        await callback.message.answer(
            f"🎨 <b>Опишите изображение</b>\n"
            f"📌 Модель: {model['name']}\n\n"
            "Отправьте текстовое описание того, что хотите увидеть.\n"
            "Чем подробнее описание — тем лучше результат!\n\n"
            "<i>Пример: Космический кот в скафандре на фоне галактики</i>",
            reply_markup=cancel_keyboard(),
            parse_mode="HTML",
        )
    await state.set_state(GenerateStates.waiting_prompt)
    await callback.answer()


@router.message(GenerateStates.waiting_prompt)
async def process_prompt(message: Message, state: FSMContext, bot: Bot, db_user: User, db_session: AsyncSession, **kwargs):
    prompt = message.text
    if not prompt or len(prompt) < 3:
        await message.answer(
            "⚠️ Слишком короткое описание. Попробуйте ещё раз.",
            reply_markup=cancel_keyboard(),
        )
        return

    # Повторная проверка доступа
    can_gen, access_type = await check_generation_access(db_session, db_user)
    if not can_gen:
        await message.answer(access_type, reply_markup=buy_packs_keyboard(), parse_mode="HTML")
        await state.clear()
        return

    # Получаем выбранную модель
    data = await state.get_data()
    model_key = data.get("model_key", "nano")
    model = MODELS.get(model_key, MODELS["nano"])

    # Отправляем статус генерации
    status_msg = await message.answer(
        "⏳ <b>Генерирую изображение...</b>\n\n"
        f"📌 Модель: {model['name']}\n"
        f"🔤 Промпт: <i>{prompt[:100]}</i>",
        parse_mode="HTML",
    )

    # Генерируем
    image_path = await generate_image(prompt, model_key)

    if not image_path or not os.path.exists(image_path):
        await status_msg.edit_text(
            "😔 <b>Не удалось сгенерировать изображение</b>\n\n"
            "Попробуйте изменить описание или попробовать позже.",
            reply_markup=after_generation_keyboard(),
            parse_mode="HTML",
        )
        await state.clear()
        return

    # Списываем генерацию
    if access_type == "balance":
        db_user.balance -= 1
    db_user.total_generations += 1

    # Сохраняем в БД
    gen = Generation(
        user_id=db_user.id,
        prompt=prompt,
        image_path=image_path,
        cost=1 if access_type != "premium" else 0,
    )
    db_session.add(gen)
    await db_session.commit()

    # Отправляем изображение
    photo = FSInputFile(image_path)
    await bot.send_photo(
        chat_id=message.chat.id,
        photo=photo,
        caption=(
            f"🎨 <b>Изображение готово!</b>\n\n"
            f"📌 {model['name']}\n"
            f"🔤 <i>{prompt[:200]}</i>"
        ),
        reply_markup=after_generation_keyboard(),
        parse_mode="HTML",
    )

    # Удаляем статусное сообщение
    try:
        await status_msg.delete()
    except Exception:
        pass

    await state.clear()
