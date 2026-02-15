import logging
from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.models import User
from keyboards.inline import main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()

WELCOME_TEXT = """
🎨 <b>NanoBanano — Генератор изображений</b>

Привет, {name}! 👋

Я умею создавать уникальные изображения по вашему описанию с помощью нейросети.

🍌 <b>NanoBanano</b> — быстрая генерация
🍌✨ <b>NanoBanano Pro</b> — макс. качество

🆓 <b>Бесплатно:</b> 3 генерации в день
💎 <b>Пакеты:</b> от 10 до 100 генераций
🌟 <b>Premium:</b> безлимитные генерации

Просто нажмите кнопку ниже! ✨
"""


@router.message(CommandStart())
async def cmd_start(message: Message, db_user: User, state: FSMContext, **kwargs):
    await state.clear()
    await message.answer(
        WELCOME_TEXT.format(name=db_user.display_name),
        reply_markup=main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery, db_user: User, state: FSMContext, **kwargs):
    await state.clear()
    # Пробуем edit_text — если не получится (фото/медиа), отправим новое сообщение
    try:
        await callback.message.edit_text(
            WELCOME_TEXT.format(name=db_user.display_name),
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    except Exception:
        # Удаляем старое сообщение (фото) и отправляем новое
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(
            WELCOME_TEXT.format(name=db_user.display_name),
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
    await callback.answer()
