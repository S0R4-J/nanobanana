import logging
import os
from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, FSInputFile
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Generation
from config import WEBAPP_URL
from keyboards.inline import profile_keyboard, gallery_page_keyboard, gallery_back_keyboard, main_menu_keyboard

logger = logging.getLogger(__name__)
router = Router()

ITEMS_PER_PAGE = 5


@router.callback_query(F.data == "profile")
async def show_profile(callback: CallbackQuery, db_user: User, db_session: AsyncSession, **kwargs):
    premium_status = "✅ Активен" if db_user.premium_active else "❌ Нет"
    premium_until = ""
    if db_user.premium_active and db_user.premium_until:
        premium_until = f"\n📅 До: {db_user.premium_until.strftime('%d.%m.%Y %H:%M')}"

    text = (
        f"👤 <b>Профиль</b>\n\n"
        f"🆔 ID: <code>{db_user.telegram_id}</code>\n"
        f"📛 Имя: {db_user.display_name}\n\n"
        f"💰 Баланс: <b>{db_user.balance}</b> генераций\n"
        f"🌟 Premium: {premium_status}{premium_until}\n"
        f"🎨 Всего генераций: {db_user.total_generations}\n"
        f"⭐ Потрачено звёзд: {db_user.total_spent_stars}\n"
    )

    await callback.message.edit_text(
        text,
        reply_markup=profile_keyboard(WEBAPP_URL),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "gallery")
async def show_gallery(callback: CallbackQuery, db_user: User, db_session: AsyncSession, **kwargs):
    await _show_gallery_page(callback, db_user, db_session, 0)


@router.callback_query(F.data.startswith("gallery_page_"))
async def gallery_page(callback: CallbackQuery, db_user: User, db_session: AsyncSession, **kwargs):
    page = int(callback.data.split("_")[-1])
    await _show_gallery_page(callback, db_user, db_session, page)


async def _show_gallery_page(callback: CallbackQuery, db_user: User, db_session: AsyncSession, page: int):
    # Считаем общее количество
    count_result = await db_session.execute(
        select(func.count(Generation.id)).where(Generation.user_id == db_user.id)
    )
    total = count_result.scalar() or 0

    if total == 0:
        await callback.message.edit_text(
            "🖼 <b>Галерея пуста</b>\n\n"
            "У вас пока нет сгенерированных изображений.\n"
            "Нажмите «🎨 Сгенерировать» чтобы создать первое!",
            reply_markup=main_menu_keyboard(),
            parse_mode="HTML",
        )
        await callback.answer()
        return

    total_pages = (total + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE
    page = max(0, min(page, total_pages - 1))

    # Получаем генерации для страницы
    result = await db_session.execute(
        select(Generation)
        .where(Generation.user_id == db_user.id)
        .order_by(Generation.created_at.desc())
        .offset(page * ITEMS_PER_PAGE)
        .limit(ITEMS_PER_PAGE)
    )
    generations = result.scalars().all()

    text = f"🖼 <b>Галерея</b> (стр. {page + 1}/{total_pages})\n\n" \
           "Нажмите на генерацию, чтобы посмотреть изображение:"

    try:
        await callback.message.edit_text(
            text,
            reply_markup=gallery_page_keyboard(page, total_pages, generations),
            parse_mode="HTML",
        )
    except Exception:
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(
            text,
            reply_markup=gallery_page_keyboard(page, total_pages, generations),
            parse_mode="HTML",
        )
    await callback.answer()


@router.callback_query(F.data.startswith("gen_view_"))
async def view_generation(callback: CallbackQuery, db_user: User, db_session: AsyncSession, **kwargs):
    parts = callback.data.split("_")
    gen_id = int(parts[2])
    gallery_page = int(parts[3]) if len(parts) > 3 else 0

    result = await db_session.execute(
        select(Generation).where(
            Generation.id == gen_id,
            Generation.user_id == db_user.id,
        )
    )
    gen = result.scalar_one_or_none()

    if not gen:
        await callback.answer("Генерация не найдена", show_alert=True)
        return

    if not gen.image_path or not os.path.exists(gen.image_path):
        await callback.answer("Файл изображения не найден", show_alert=True)
        return

    date = gen.created_at.strftime("%d.%m.%Y %H:%M")
    caption = (
        f"🎨 <b>Генерация #{gen.id}</b>\n\n"
        f"🔤 <i>{gen.prompt[:200]}</i>\n"
        f"📅 {date}"
    )

    photo = FSInputFile(gen.image_path)
    try:
        await callback.message.delete()
    except Exception:
        pass
    await callback.message.answer_photo(
        photo=photo,
        caption=caption,
        reply_markup=gallery_back_keyboard(gallery_page),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery, **kwargs):
    await callback.answer()
