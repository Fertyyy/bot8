from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery
from bot.database.db import db
from bot.config import settings

class MaintenanceMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message | CallbackQuery,
        data: Dict[str, Any]
    ) -> Any:
        # Check if maintenance mode is ON
        res = await db.fetchrow("SELECT value FROM settings WHERE key = 'maintenance'")
        is_maintenance = res and res[0] == 'on'
        
        user_id = event.from_user.id
        
        # Superadmins bypass maintenance
        if is_maintenance and user_id != settings.SUPERADMIN_ID:
            # Also check if user is an admin
            admin = await db.fetchrow("SELECT level FROM admins WHERE user_id = ?", user_id)
            if not admin:
                if isinstance(event, Message):
                    await event.answer("⚠️ Бот находится на техническом обслуживании. Пожалуйста, попробуйте позже.")
                elif isinstance(event, CallbackQuery):
                    await event.answer("⚠️ Бот находится на техническом обслуживании.", show_alert=True)
                return
        
        return await handler(event, data)
