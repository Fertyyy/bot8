import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from bot.config import settings
from bot.database.db import db
from bot.handlers import user, admin, common
from bot.middlewares.maintenance import MaintenanceMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

# Initialize Bot and Dispatcher
bot = Bot(
    token=settings.BOT_TOKEN,
    default=DefaultBotProperties(parse_mode="HTML")
)
dp = Dispatcher()

async def on_startup(bot: Bot):
    # Initialize DB
    await db.connect()
    
    # Set webhook if configured
    if settings.WEBHOOK_HOST:
        webhook_url = f"{settings.WEBHOOK_HOST.rstrip('/')}{settings.WEBHOOK_PATH}"
        await bot.set_webhook(webhook_url)
        logging.info(f"Webhook set to: {webhook_url}")
    else:
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("Webhook deleted, using polling or manual start")

async def on_shutdown(bot: Bot):
    logging.info("Shutting down...")
    await db.disconnect()

def init_app() -> web.Application:
    # Middlewares
    dp.message.middleware(MaintenanceMiddleware())
    dp.callback_query.middleware(MaintenanceMiddleware())
    
    # Include routers
    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(user.router)
    
    # Register startup and shutdown handlers
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    app = web.Application()
    
    # Register webhook handler
    webhook_requests_handler = SimpleRequestHandler(
        dispatcher=dp,
        bot=bot
    )
    webhook_requests_handler.register(app, path=settings.WEBHOOK_PATH)
    
    # This connects aiogram lifecycle to aiohttp lifecycle
    setup_application(app, dp, bot=bot)
    
    return app

# Expose app for gunicorn
app = init_app()

async def main():
    if settings.WEBHOOK_HOST:
        # If running manually via python bot/main.py but with webhook enabled
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, host="0.0.0.0", port=settings.PORT)
        await site.start()
        logging.info(f"Started web server on port {settings.PORT}")
        await asyncio.Event().wait()
    else:
        # Fallback to polling
        logging.info("Starting polling...")
        await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
