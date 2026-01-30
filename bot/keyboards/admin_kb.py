from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def admin_main_kb(level: int):
    builder = InlineKeyboardBuilder()
    
    # Level 1+
    builder.row(InlineKeyboardButton(text="📩 Предложения", callback_data="admin_suggestions"))
    builder.row(InlineKeyboardButton(text="🎫 Тикеты (Фидбек)", callback_data="admin_tickets"))
    builder.row(InlineKeyboardButton(text="📝 Управление контентом", callback_data="admin_content_manage"))
    
    # Level 2+
    if level >= 2:
        builder.row(InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"))
        builder.row(InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast"))
        
    # Level 3
    if level >= 3:
        builder.row(InlineKeyboardButton(text="👑 Админы", callback_data="admin_manage_admins"))
        builder.row(InlineKeyboardButton(text="⚙️ Настройки бота", callback_data="admin_settings"))
        builder.row(InlineKeyboardButton(text="🖼 Сменить баннер", callback_data="admin_change_banner"))
        
    builder.row(InlineKeyboardButton(text="⬅️ Выход", callback_data="main_menu"))
    return builder.as_markup()

def admin_content_sections_kb():
    builder = InlineKeyboardBuilder()
    sections = {
        "news": "🌿 Новости",
        "events": "📅 События",
        "operators": "🛰 Операторы",
        "guides": "📚 Гайды",
        "factories": "⚙️ Заводы",
        "promocodes": "🎁 Промокоды",
        "gal_photo": "📸 Фото Галерея",
        "gal_video": "🎥 Видео Галерея",
        "gal_memes": "🤡 Мемы"
    }
    for cat, name in sections.items():
        builder.row(InlineKeyboardButton(text=name, callback_data=f"adm_manage_{cat}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main"))
    return builder.as_markup()

def content_item_kb(id, category):
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm_del_{category}_{id}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"adm_manage_{category}"))
    return builder.as_markup()
