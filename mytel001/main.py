"""
Main entry point for the Telegram Bot.

Uses Channel-as-Database architecture instead of SQL.
All data is stored in Telegram channels as JSON messages.
"""

import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode

from config import settings
from handlers import admin_router, user_router, common_router


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Main function to start the bot."""
    logger.info("Starting bot...")
    
    # Create bot and dispatcher
    bot = Bot(token=settings.BOT_TOKEN, parse_mode=ParseMode.HTML)
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Register routers (order matters: common first, then user, then admin)
    dp.include_router(common_router)
    dp.include_router(user_router)
    dp.include_router(admin_router)
    
    # Set bot commands for easy access
    from aiogram.types import BotCommand
    await bot.set_my_commands([
        BotCommand(command="start", description="Open main menu"),
    ])
    
    logger.info("Bot started successfully!")
    logger.info(f"Catalog Channel: {settings.CATALOG_CHANNEL_ID}")
    logger.info(f"Database Channel: {settings.DATABASE_CHANNEL_ID}")
    logger.info(f"Admin Group: {settings.ADMIN_GROUP_ID}")
    
    try:
        # Start polling
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())
