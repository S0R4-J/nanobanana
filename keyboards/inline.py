from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo
)
from config import PRICES, PREMIUM_PRICES


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎨 Сгенерировать изображение", callback_data="gen_start")],
        [
            InlineKeyboardButton(text="👤 Профиль", callback_data="profile"),
            InlineKeyboardButton(text="🖼 Галерея", callback_data="gallery"),
        ],
        [InlineKeyboardButton(text="💎 Купить генерации", callback_data="buy_packs")],
        [InlineKeyboardButton(text="🌟 Premium", callback_data="buy_premium")],
    ])


def model_select_keyboard() -> InlineKeyboardMarkup:
    """Выбор модели генерации."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🍌 NanoBanano — быстрая", callback_data="model_nano")],
        [InlineKeyboardButton(text="🍌✨ NanoBanano Pro — макс. качество", callback_data="model_pro")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
    ])


def buy_packs_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for key, pack in PRICES.items():
        buttons.append([
            InlineKeyboardButton(
                text=pack["label"],
                callback_data=f"pay_{key}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def buy_premium_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    for key, plan in PREMIUM_PRICES.items():
        buttons.append([
            InlineKeyboardButton(
                text=plan["label"],
                callback_data=f"pay_{key}"
            )
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def after_generation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Ещё раз", callback_data="gen_start"),
            InlineKeyboardButton(text="🏠 Меню", callback_data="back_main"),
        ],
    ])


def profile_keyboard(webapp_url: str = "") -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="🖼 Мои генерации", callback_data="gallery")],
        [InlineKeyboardButton(text="💎 Купить генерации", callback_data="buy_packs")],
        [InlineKeyboardButton(text="🌟 Premium", callback_data="buy_premium")],
    ]
    if webapp_url:
        buttons.append([
            InlineKeyboardButton(
                text="📱 Открыть ЛК",
                web_app=WebAppInfo(url=f"{webapp_url}/")
            )
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_keyboard(webapp_url: str = "") -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="📨 Рассылка", callback_data="admin_broadcast")],
        [InlineKeyboardButton(text="💰 Выдать баланс", callback_data="admin_give_balance")],
    ]
    if webapp_url:
        buttons.append([
            InlineKeyboardButton(
                text="🖥 Открыть админ-панель",
                web_app=WebAppInfo(url=f"{webapp_url}/admin.html")
            )
        ])
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="back_main")]
    ])


def gallery_page_keyboard(page: int, total_pages: int, generations=None) -> InlineKeyboardMarkup:
    buttons = []
    if generations:
        for i, gen in enumerate(generations):
            label = f"{i + 1}. {gen.prompt[:40]}"
            buttons.append([InlineKeyboardButton(
                text=label,
                callback_data=f"gen_view_{gen.id}_{page}"
            )])
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"gallery_page_{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"gallery_page_{page + 1}"))
    if nav:
        buttons.append(nav)
    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def gallery_back_keyboard(page: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад к галерее", callback_data=f"gallery_page_{page}")],
        [InlineKeyboardButton(text="🏠 Меню", callback_data="back_main")],
    ])
