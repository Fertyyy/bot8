from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import InlineKeyboardBuilder, InlineKeyboardButton
from bot.database.db import db
from bot.keyboards.admin_kb import admin_main_kb, admin_content_sections_kb, content_item_kb
from bot.utils.states import ContentStates, GalleryStates, AdminStates, TicketStates
from bot.config import settings
import logging
import asyncio

router = Router()

def get_cat_name(cat):
    categories = {
        "news": "🌿 Новости",
        "events": "📅 События",
        "operators": "🛰 Операторы",
        "guides": "📚 Гайды",
        "factories": "⚙️ Заводы",
        "promocodes": "🎁 Промокоды",
        "gal_photo": "📸 Фото",
        "gal_video": "🎥 Видео",
        "gal_memes": "🤡 Мемы"
    }
    return categories.get(cat, cat)

async def get_admin_level(user_id):
    if user_id == settings.SUPERADMIN_ID:
        return 3
    res = await db.fetchrow("SELECT level FROM admins WHERE user_id = ?", user_id)
    return res[0] if res else 0

@router.message(Command("admin"))
async def cmd_admin(message: types.Message):
    level = await get_admin_level(message.from_user.id)
    if level == 0:
        return
    
    await message.answer("<b>🛡 Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_main_kb(level))

@router.callback_query(F.data == "admin_main")
async def back_to_admin_main(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level == 0: return
    await callback.message.edit_text("<b>🛡 Админ-панель</b>\n\nВыберите действие:", reply_markup=admin_main_kb(level))

# --- SUGGESTIONS MODERATION ---
@router.callback_query(F.data == "admin_suggestions")
async def admin_suggestions_list(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 1: return
    
    suggestions = await db.fetch("SELECT id, category, content_text FROM suggestions WHERE status = 'pending' LIMIT 10")
    if not suggestions:
        await callback.message.edit_text("Нет новых предложений.", reply_markup=admin_main_kb(level))
        return
    
    text = "<b>📥 Список предложений (последние 10):</b>\n\n"
    builder = InlineKeyboardBuilder()
    
    for s_id, cat, s_text in suggestions:
        text += f"#{s_id} [{get_cat_name(cat)}]: {s_text[:30]}...\n"
        builder.row(InlineKeyboardButton(text=f"Просмотр #{s_id}", callback_data=f"asug_{s_id}"))
    
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("asug_"))
async def admin_suggestion_view(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 1: return
    
    s_id = int(callback.data.split("_")[1])
    s = await db.fetchrow("SELECT id, user_id, category, type, content_text, file_id FROM suggestions WHERE id = ?", s_id)
    
    if not s:
        await callback.answer("Предложение не найдено.")
        return
    
    id, u_id, cat, c_type, text, f_id = s
    caption = f"<b>Предложение #{id}</b>\nКатегория: {get_cat_name(cat)}\nОт: {u_id}\n\n{text}"
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✅ Одобрить", callback_data=f"asugok_{id}"))
    builder.row(InlineKeyboardButton(text="❌ Отклонить", callback_data=f"asugno_{id}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_suggestions"))
    
    if f_id:
        if c_type == 'photo':
            await callback.message.answer_photo(f_id, caption=caption, reply_markup=builder.as_markup())
        else:
            await callback.message.answer_video(f_id, caption=caption, reply_markup=builder.as_markup())
        await callback.message.delete()
    else:
        await callback.message.edit_text(caption, reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("asugok_"))
async def admin_suggestion_approve(callback: types.CallbackQuery):
    s_id = int(callback.data.split("_")[1])
    s = await db.fetchrow("SELECT user_id, category, type, content_text, file_id FROM suggestions WHERE id = ?", s_id)
    if not s: return
    
    u_id, cat, c_type, text, f_id = s
    
    if cat.startswith("gal_"):
        gal_cat = cat.split("_")[1]
        await db.execute(
            "INSERT INTO gallery (category, type, file_id, caption) VALUES (?, ?, ?, ?)",
            gal_cat, c_type, f_id, text
        )
    else:
        await db.execute(
            "INSERT INTO content (category, type, content_text, file_id) VALUES (?, ?, ?, ?)",
            cat, c_type, text, f_id
        )
        
    await db.execute("UPDATE suggestions SET status = 'approved' WHERE id = ?", s_id)
    await callback.answer("Одобрено!")
    
    try:
        await callback.bot.send_message(u_id, "🎉 Ваше предложение было одобрено и опубликовано!")
    except: pass
    
    await admin_suggestions_list(callback)

@router.callback_query(F.data.startswith("asugno_"))
async def admin_suggestion_reject(callback: types.CallbackQuery):
    s_id = int(callback.data.split("_")[1])
    await db.execute("UPDATE suggestions SET status = 'rejected' WHERE id = ?", s_id)
    await callback.answer("Отклонено.")
    await admin_suggestions_list(callback)

# --- TICKETS ---
@router.callback_query(F.data == "admin_tickets")
async def admin_tickets_list(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 1: return
    
    tickets = await db.fetch("SELECT id, user_id, text FROM tickets WHERE status = 'open' LIMIT 10")
    if not tickets:
        await callback.message.edit_text("Нет открытых тикетов.", reply_markup=admin_main_kb(level))
        return
    
    text = "<b>🎫 Открытые тикеты:</b>\n\n"
    builder = InlineKeyboardBuilder()
    for t_id, u_id, t_text in tickets:
        text += f"#{t_id} [{u_id}]: {t_text[:30]}...\n"
        builder.row(InlineKeyboardButton(text=f"Ответить #{t_id}", callback_data=f"aticket_{t_id}"))
    
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main"))
    await callback.message.edit_text(text, reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("aticket_"))
async def admin_ticket_view(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    t_id = int(callback.data.split("_")[1])
    t = await db.fetchrow("SELECT user_id, text FROM tickets WHERE id = ?", t_id)
    if not t: return
    
    await state.update_data(reply_ticket_id=t_id, reply_user_id=t[0])
    await callback.message.edit_text(
        f"<b>Тикет #{t_id}</b>\nОт: {t[0]}\n\n{t[1]}\n\nВведите ответ:",
        reply_markup=InlineKeyboardBuilder().row(InlineKeyboardButton(text="Отмена", callback_data="admin_tickets")).as_markup()
    )
    await state.set_state(TicketStates.waiting_for_reply)

@router.message(TicketStates.waiting_for_reply)
async def admin_ticket_reply_send(message: types.Message, state: FSMContext):
    data = await state.get_data()
    t_id = data.get("reply_ticket_id")
    u_id = data.get("reply_user_id")
    
    await db.execute("INSERT INTO ticket_replies (ticket_id, admin_id, text) VALUES (?, ?, ?)", t_id, message.from_user.id, message.text)
    await db.execute("UPDATE tickets SET status = 'closed' WHERE id = ?", t_id)
    
    try:
        await message.bot.send_message(u_id, f"<b>📩 Ответ от администратора:</b>\n\n{message.text}")
    except: pass
    
    await message.answer("Ответ отправлен, тикет закрыт.")
    await state.clear()
    level = await get_admin_level(message.from_user.id)
    await message.answer("<b>🛡 Админ-панель</b>", reply_markup=admin_main_kb(level))

# --- CONTENT MANAGEMENT ---
@router.callback_query(F.data == "admin_content_manage")
async def admin_content_manage(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.edit_text("Выберите раздел для управления:", reply_markup=admin_content_sections_kb())

@router.callback_query(F.data.startswith("adm_manage_"))
async def admin_section_manage(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    cat = callback.data.replace("adm_manage_", "")
    await state.update_data(current_manage_cat=cat)
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Добавить", callback_data=f"adm_add_{cat}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_content_manage"))
    
    await callback.message.edit_text(f"Управление разделом: <b>{get_cat_name(cat)}</b>", reply_markup=builder.as_markup())

@router.callback_query(F.data.startswith("adm_add_"))
async def admin_add_content_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    cat = callback.data.replace("adm_add_", "")
    await state.update_data(add_cat=cat)
    await callback.message.edit_text(f"Отправьте текст для раздела <b>{get_cat_name(cat)}</b> (или 'пропустить'):")
    await state.set_state(ContentStates.waiting_for_text)

@router.message(ContentStates.waiting_for_text)
async def admin_add_content_text(message: types.Message, state: FSMContext):
    text = message.text if message.text != 'пропустить' else ""
    data = await state.get_data()
    if data.get("edit_id"):
        await state.update_data(edit_text=text)
    else:
        await state.update_data(add_text=text)
    await message.answer("Теперь отправьте фото или видео (или 'пропустить'):")
    await state.set_state(ContentStates.waiting_for_media)

@router.message(ContentStates.waiting_for_media)
async def admin_save_content(message: types.Message, state: FSMContext):
    data = await state.get_data()
    cat = data.get("add_cat") or data.get("edit_cat")
    text = data.get("add_text") or data.get("edit_text")
    edit_id = data.get("edit_id")
    
    file_id = None
    c_type = "text"
    
    if message.text != 'пропустить':
        if message.photo:
            file_id = message.photo[-1].file_id
            c_type = "photo"
        elif message.video:
            file_id = message.video.file_id
            c_type = "video"
        
    if edit_id:
        if cat.startswith("gal_"):
            await db.execute(
                "UPDATE gallery SET type = ?, file_id = ?, caption = ? WHERE id = ?",
                c_type, file_id, text, edit_id
            )
        else:
            await db.execute(
                "UPDATE content SET type = ?, content_text = ?, file_id = ? WHERE id = ?",
                c_type, text, file_id, edit_id
            )
        await message.answer("✅ Контент обновлен!")
    else:
        if cat.startswith("gal_"):
            gal_cat = cat.split("_")[1]
            await db.execute(
                "INSERT INTO gallery (category, type, file_id, caption) VALUES (?, ?, ?, ?)",
                gal_cat, c_type, file_id, text
            )
        else:
            await db.execute(
                "INSERT INTO content (category, type, content_text, file_id) VALUES (?, ?, ?, ?)",
                cat, c_type, text, file_id
            )
        await message.answer("✅ Контент добавлен!")
        
    await state.clear()
    level = await get_admin_level(message.from_user.id)
    await message.answer("<b>🛡 Админ-панель</b>", reply_markup=admin_main_kb(level))

# --- STATS ---
@router.callback_query(F.data == "admin_stats")
async def admin_stats_view(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 2: return
    
    user_count = await db.fetchrow("SELECT COUNT(*) FROM users")
    ticket_count = await db.fetchrow("SELECT COUNT(*) FROM tickets WHERE status = 'open'")
    sug_count = await db.fetchrow("SELECT COUNT(*) FROM suggestions WHERE status = 'pending'")
    
    # Activity in sections
    content_stats = await db.fetch("SELECT category, COUNT(*) FROM content GROUP BY category")
    gallery_stats = await db.fetch("SELECT category, COUNT(*) FROM gallery GROUP BY category")
    
    text = (
        f"<b>📊 Статистика:</b>\n\n"
        f"👥 Пользователей: {user_count[0]}\n"
        f"🎫 Открытых тикетов: {ticket_count[0]}\n"
        f"💡 Новых предложений: {sug_count[0]}\n\n"
        f"<b>Наполнение разделов:</b>\n"
    )
    
    for cat, count in content_stats:
        text += f"- {get_cat_name(cat)}: {count}\n"
    for cat, count in gallery_stats:
        text += f"- Галерея ({get_cat_name(cat)}): {count}\n"
        
    await callback.message.edit_text(text, reply_markup=admin_main_kb(level))

# --- BROADCAST ---
@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 2: return
    await callback.message.edit_text("Введите текст для рассылки всем пользователям:")
    await state.set_state(AdminStates.waiting_for_broadcast)

@router.message(AdminStates.waiting_for_broadcast)
async def admin_broadcast_send(message: types.Message, state: FSMContext):
    users = await db.fetch("SELECT user_id FROM users")
    count = 0
    for (u_id,) in users:
        try:
            await message.bot.send_message(u_id, message.text)
            count += 1
            await asyncio.sleep(0.05)
        except: pass
    
    await message.answer(f"✅ Рассылка завершена. Отправлено {count} пользователям.")
    await state.clear()
    level = await get_admin_level(message.from_user.id)
    await message.answer("<b>🛡 Админ-панель</b>", reply_markup=admin_main_kb(level))

# --- BANNER ---
@router.callback_query(F.data == "admin_change_banner")
async def admin_banner_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 3: return
    await callback.message.edit_text("Отправьте фото для нового баннера главного меню:")
    await state.set_state(AdminStates.waiting_for_banner)

@router.message(AdminStates.waiting_for_banner, F.photo)
async def admin_banner_save(message: types.Message, state: FSMContext):
    file_id = message.photo[-1].file_id
    await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('main_banner', ?)", file_id)
    await message.answer("✅ Баннер обновлен!")
    await state.clear()
    level = await get_admin_level(message.from_user.id)
    await message.answer("<b>🛡 Админ-панель</b>", reply_markup=admin_main_kb(level))

# --- SETTINGS (MAINTENANCE) ---
@router.callback_query(F.data == "admin_settings")
async def admin_settings_view(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 3: return
    
    res = await db.fetchrow("SELECT value FROM settings WHERE key = 'maintenance'")
    status = res[0] if res else 'off'
    
    new_status = 'off' if status == 'on' else 'on'
    btn_text = "🔴 Выключить режим техобслуживания" if status == 'on' else "🟢 Включить режим техобслуживания"
    
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text=btn_text, callback_data=f"adm_maint_{new_status}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main"))
    
    await callback.message.edit_text(
        f"<b>⚙️ Настройки бота</b>\n\nРежим техобслуживания: <b>{status.upper()}</b>",
        reply_markup=builder.as_markup()
    )

@router.callback_query(F.data.startswith("adm_maint_"))
async def admin_maintenance_toggle(callback: types.CallbackQuery):
    status = callback.data.split("_")[2]
    await db.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('maintenance', ?)", status)
    await callback.answer(f"Режим техобслуживания: {status}")
    await admin_settings_view(callback)

# --- ADMIN MANAGEMENT ---
@router.callback_query(F.data == "admin_manage_admins")
async def admin_manage_list(callback: types.CallbackQuery):
    await callback.answer()
    level = await get_admin_level(callback.from_user.id)
    if level < 3: return
    
    admins = await db.fetch("SELECT user_id, level FROM admins")
    text = "<b>👑 Список администраторов:</b>\n\n"
    builder = InlineKeyboardBuilder()
    for a_id, a_lvl in admins:
        text += f"ID: {a_id}, Уровень: {a_lvl}\n"
        if a_id != settings.SUPERADMIN_ID:
            builder.row(InlineKeyboardButton(text=f"Удалить {a_id}", callback_data=f"adm_rem_{a_id}"))
            
    builder.row(InlineKeyboardButton(text="➕ Добавить админа", callback_data="adm_add_admin"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_main"))
    
    await callback.message.edit_text(text, reply_markup=builder.as_markup())

@router.callback_query(F.data == "adm_add_admin")
async def adm_add_admin_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_text("Введите ID пользователя и уровень (через пробел), например: 1234567 1")
    await state.set_state(AdminStates.waiting_for_admin_id)

@router.message(AdminStates.waiting_for_admin_id)
async def adm_add_admin_finish(message: types.Message, state: FSMContext):
    try:
        u_id, u_lvl = map(int, message.text.split())
        await db.execute("INSERT OR REPLACE INTO admins (user_id, level) VALUES (?, ?)", u_id, u_lvl)
        await message.answer(f"✅ Пользователь {u_id} теперь админ уровня {u_lvl}")
    except:
        await message.answer("❌ Ошибка формата. Нужно: ID УРОВЕНЬ")
    await state.clear()
    level = await get_admin_level(message.from_user.id)
    await message.answer("<b>🛡 Админ-панель</b>", reply_markup=admin_main_kb(level))

@router.callback_query(F.data.startswith("adm_rem_"))
async def adm_rem_admin(callback: types.CallbackQuery):
    u_id = int(callback.data.split("_")[2])
    await db.execute("DELETE FROM admins WHERE user_id = ?", u_id)
    await callback.answer("Админ удален")
    await admin_manage_list(callback)

# --- DELETE CONTENT ---
@router.callback_query(F.data.startswith("adm_del_"))
async def admin_delete_content(callback: types.CallbackQuery, state: FSMContext):
    parts = callback.data.split("_")
    # adm_del_{cat}_{id} or adm_del_gal_{subcat}_{id}
    if parts[2] == "gal":
        cat = f"gal_{parts[3]}"
        item_id = int(parts[4])
        await db.execute("DELETE FROM gallery WHERE id = ?", item_id)
    else:
        cat = parts[2]
        item_id = int(parts[3])
        await db.execute("DELETE FROM content WHERE id = ?", item_id)
        
    await callback.answer("Удалено")
    
    # Return to section management
    await state.update_data(current_manage_cat=cat)
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="➕ Добавить", callback_data=f"adm_add_{cat}"))
    builder.row(InlineKeyboardButton(text="⬅️ Назад", callback_data="admin_content_manage"))
    
    try:
        await callback.message.edit_text(f"Управление разделом: <b>{get_cat_name(cat)}</b>", reply_markup=builder.as_markup())
    except:
        await callback.message.answer(f"Управление разделом: <b>{get_cat_name(cat)}</b>", reply_markup=builder.as_markup())
        await callback.message.delete()

@router.callback_query(F.data.startswith("adm_edit_"))
async def admin_edit_content_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.answer()
    # adm_edit_{cat}_{id} or adm_edit_gal_{subcat}_{id}
    parts = callback.data.split("_")
    if parts[2] == "gal":
        cat = f"gal_{parts[3]}"
        item_id = int(parts[4])
    else:
        cat = parts[2]
        item_id = int(parts[3])
    
    await state.update_data(edit_cat=cat, edit_id=item_id)
    await callback.message.edit_text(f"Редактирование. Отправьте новый текст (или 'пропустить'):")
    await state.set_state(ContentStates.waiting_for_text) # Reuse states
    # I should actually have a separate state for editing to know it's an UPDATE not INSERT
