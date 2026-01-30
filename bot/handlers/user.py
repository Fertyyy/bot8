from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder, InlineKeyboardButton
from bot.database.db import db
from bot.keyboards.user_kb import back_to_main_kb, gallery_kb
from bot.utils.states import SuggestStates, TicketStates
from aiogram.fsm.context import FSMContext
import logging

router = Router()

@router.callback_query(F.data.in_({"news", "events", "operators", "guides", "factories", "promocodes"}))
async def show_section(callback: types.CallbackQuery):
    await callback.answer()
    await show_content_page(callback, callback.data, 0)

async def show_content_page(callback: types.CallbackQuery, category: str, page: int):
    titles = {
        "news": "🌿 Новости",
        "events": "📅 События",
        "operators": "🛰 Операторы",
        "guides": "📚 Гайды",
        "factories": "⚙️ Заводы",
        "promocodes": "🎁 Промокоды"
    }
    
    items = await db.fetch("SELECT id, type, content_text, file_id FROM content WHERE category = ? ORDER BY id DESC", category)
    
    if not items:
        await callback.message.edit_text(f"<b>{titles[category]}</b>\n\nЗдесь пока ничего нет.", reply_markup=back_to_main_kb())
        return

    page = page % len(items)
    id, c_type, text, file_id = items[page]
    
    caption = f"<b>{titles[category]}</b> ({page+1}/{len(items)})\n\n{text}"
    
    builder = InlineKeyboardBuilder()
    if len(items) > 1:
        builder.row(
            InlineKeyboardButton(text="⬅️", callback_data=f"page_{category}_{page-1}"),
            InlineKeyboardButton(text="➡️", callback_data=f"page_{category}_{page+1}")
        )
    
    # Add Admin Edit/Delete buttons if user is admin
    from bot.handlers.admin import get_admin_level
    level = await get_admin_level(callback.from_user.id)
    if level >= 1:
        builder.row(
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"adm_edit_{category}_{id}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm_del_{category}_{id}")
        )
        
    builder.row(InlineKeyboardButton(text="⬅️ Назад в меню", callback_data="main_menu"))
    
    if file_id:
        media = types.InputMediaPhoto(media=file_id, caption=caption) if c_type == 'photo' else types.InputMediaVideo(media=file_id, caption=caption)
        try:
            await callback.message.edit_media(media=media, reply_markup=builder.as_markup())
        except:
            if c_type == 'photo':
                await callback.message.answer_photo(file_id, caption=caption, reply_markup=builder.as_markup())
            else:
                await callback.message.answer_video(file_id, caption=caption, reply_markup=builder.as_markup())
            await callback.message.delete()
    else:
        await callback.message.edit_text(caption, reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("page_"))
async def handle_pagination(callback: types.CallbackQuery):
    await callback.answer()
    parts = callback.data.split("_")
    category = parts[1]
    page = int(parts[2])
    await show_content_page(callback, category, page)

@router.callback_query(F.data == "gallery")
async def show_gallery_menu(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("<b>🖼 Галерея</b>\n\nВыберите подраздел:", reply_markup=gallery_kb())

@router.callback_query(F.data.startswith("gal_"))
async def show_gallery_category(callback: types.CallbackQuery):
    await callback.answer()
    parts = callback.data.split("_")
    category = parts[1]
    page = int(parts[2]) if len(parts) > 2 else 0
    await show_gallery_page(callback, category, page)

async def show_gallery_page(callback: types.CallbackQuery, category: str, page: int):
    titles = {
        "photo": "📸 Фото",
        "video": "🎥 Видео",
        "memes": "🤡 Мемы"
    }
    
    items = await db.fetch("SELECT id, type, file_id, caption FROM gallery WHERE category = ? ORDER BY id DESC", category)
    
    if not items:
        await callback.message.edit_text(f"<b>{titles[category]}</b>\n\nЗдесь пока ничего нет.", reply_markup=gallery_kb())
        return

    page = page % len(items)
    id, g_type, file_id, caption = items[page]
    
    full_caption = f"<b>{titles[category]}</b> ({page+1}/{len(items)})\n\n{caption or ''}"
    
    builder = InlineKeyboardBuilder()
    if len(items) > 1:
        builder.row(
            InlineKeyboardButton(text="⬅️", callback_data=f"gal_{category}_{page-1}"),
            InlineKeyboardButton(text="➡️", callback_data=f"gal_{category}_{page+1}")
        )

    # Add Admin Edit/Delete buttons if user is admin
    from bot.handlers.admin import get_admin_level
    level = await get_admin_level(callback.from_user.id)
    if level >= 1:
        builder.row(
            InlineKeyboardButton(text="✏️ Редактировать", callback_data=f"adm_edit_gal_{category}_{id}"),
            InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm_del_gal_{category}_{id}")
        )
        
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="gallery"))
    
    media = types.InputMediaPhoto(media=file_id, caption=full_caption) if g_type == 'photo' else types.InputMediaVideo(media=file_id, caption=full_caption)
    
    try:
        await callback.message.edit_media(media=media, reply_markup=builder.as_markup())
    except:
        if g_type == 'photo':
            await callback.message.answer_photo(file_id, caption=full_caption, reply_markup=builder.as_markup())
        else:
            await callback.message.answer_video(file_id, caption=full_caption, reply_markup=builder.as_markup())
        await callback.message.delete()

# --- SUGGEST CONTENT ---
@router.callback_query(F.data == "suggest_content")
async def suggest_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    builder = InlineKeyboardBuilder()
    categories = {
        "news": "🌿 Новости",
        "events": "📅 События",
        "operators": "🛰 Операторы",
        "guides": "📚 Гайды",
        "factories": "⚙️ Заводы",
        "promocodes": "🎁 Промокоды",
        "gal_photo": "📸 Фото в галерею",
        "gal_video": "🎥 Видео в галерею",
        "gal_memes": "🤡 Мемы"
    }
    for cat, name in categories.items():
        builder.row(InlineKeyboardButton(text=name, callback_data=f"sugcat_{cat}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="main_menu"))
    
    await callback.message.edit_text("<b>💡 Предложить контент</b>\n\nВыберите категорию:", reply_markup=builder.as_markup())
    await state.set_state(SuggestStates.waiting_for_category)

@router.callback_query(F.data.startswith("sugcat_"))
async def suggest_category_selected(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    category = callback.data.split("_")[1]
    await state.update_data(suggest_category=category)
    await callback.message.edit_text(
        f"Вы выбрали категорию: <b>{category}</b>\n\n"
        "Пожалуйста, отправьте ваш контент (текст, фото или видео).",
        reply_markup=back_to_main_kb()
    )
    await state.set_state(SuggestStates.waiting_for_content)

@router.message(SuggestStates.waiting_for_content)
async def suggest_content_received(message: types.Message, state: FSMContext):
    data = await state.get_data()
    category = data.get("suggest_category")
    
    content_text = message.text or message.caption or ""
    file_id = None
    c_type = "text"
    
    if message.photo:
        file_id = message.photo[-1].file_id
        c_type = "photo"
    elif message.video:
        file_id = message.video.file_id
        c_type = "video"
        
    await db.execute(
        "INSERT INTO suggestions (user_id, category, type, content_text, file_id) VALUES (?, ?, ?, ?, ?)",
        message.from_user.id, category, c_type, content_text, file_id
    )
    
    await message.answer("✅ Спасибо! Ваше предложение отправлено на модерацию.", reply_markup=back_to_main_kb())
    await state.clear()

# --- FEEDBACK (TICKETS) ---
@router.callback_query(F.data == "feedback")
async def feedback_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_text(
        "<b>💬 Обратная связь</b>\n\n"
        "Пожалуйста, напишите ваше сообщение администраторам. Мы постараемся ответить как можно быстрее.",
        reply_markup=back_to_main_kb()
    )
    await state.set_state(TicketStates.waiting_for_text)

@router.message(TicketStates.waiting_for_text)
async def feedback_text_received(message: types.Message, state: FSMContext):
    await db.execute(
        "INSERT INTO tickets (user_id, text) VALUES (?, ?)",
        message.from_user.id, message.text
    )
    await message.answer("✅ Ваше сообщение отправлено. Ожидайте ответа администраторов.", reply_markup=back_to_main_kb())
    await state.clear()
