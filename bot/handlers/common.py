from aiogram import Router, types
from aiogram.filters import Command
from bot.database.db import db
from bot.keyboards.user_kb import main_menu_kb
from bot.config import settings
import logging

router = Router()

@router.message(Command("start"))
async def cmd_start(message: types.Message):
    # Register user
    await db.execute(
        "INSERT INTO users (user_id, username, full_name) VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET username = EXCLUDED.username, full_name = EXCLUDED.full_name",
        message.from_user.id, message.from_user.username, message.from_user.full_name
    )
    
    # Get banner from settings
    banner_id = await db.fetchrow("SELECT value FROM settings WHERE key = 'main_banner'")
    
    welcome_text = (
        f"<b>Arknights: Endfield Community Bot</b>\n\n"
        f"Добро пожаловать, {message.from_user.full_name}!\n"
        f"Выберите интересующий вас раздел в меню ниже."
    )
    
    if banner_id and banner_id[0]:
        try:
            await message.answer_photo(banner_id[0], caption=welcome_text, reply_markup=main_menu_kb())
            return
        except Exception:
            pass
            
    await message.answer(welcome_text, reply_markup=main_menu_kb())

@router.callback_query(lambda c: c.data == "main_menu")
async def back_to_main(callback: types.CallbackQuery):
    await callback.answer()
    banner_id = await db.fetchrow("SELECT value FROM settings WHERE key = 'main_banner'")
    welcome_text = (
        f"<b>Arknights: Endfield Community Bot</b>\n\n"
        f"Добро пожаловать, {callback.from_user.full_name}!\n"
        f"Выберите интересующий вас раздел в меню ниже."
    )
    
    if banner_id and banner_id[0]:
        try:
            await callback.message.edit_media(
                media=types.InputMediaPhoto(media=banner_id[0], caption=welcome_text),
                reply_markup=main_menu_kb()
            )
            return
        except Exception:
            pass
            
    try:
        await callback.message.edit_text(welcome_text, reply_markup=main_menu_kb())
    except Exception:
        await callback.message.answer(welcome_text, reply_markup=main_menu_kb())
        await callback.message.delete()
