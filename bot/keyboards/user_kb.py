from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def main_menu_kb():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="🌿 Новости", callback_data="news"))
    builder.row(InlineKeyboardButton(text="📅 События", callback_data="events"))
    builder.row(
        InlineKeyboardButton(text="🛰 Операторы", callback_data="operators"),
        InlineKeyboardButton(text="📚 Гайды", callback_data="guides")
    )
    builder.row(
        InlineKeyboardButton(text="⚙️ Заводы", callback_data="factories"),
        InlineKeyboardButton(text="🎁 Промокоды", callback_data="promocodes")
    )
    builder.row(InlineKeyboardButton(text="🖼 Галерея", callback_data="gallery"))
    builder.row(
        InlineKeyboardButton(text="💡 Предложить контент", callback_data="suggest_content"),
        InlineKeyboardButton(text="💬 Обратная связь", callback_data="feedback")
    )
    return builder.as_markup()

def back_to_main_kb():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="main_menu"))
    return builder.as_markup()

def gallery_kb():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📸 Фото", callback_data="gal_photo"))
    builder.row(InlineKeyboardButton(text="🎥 Видео", callback_data="gal_video"))
    builder.row(InlineKeyboardButton(text="🤡 Мемы", callback_data="gal_memes"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="main_menu"))
    return builder.as_markup()
