"""
Common handlers for the Telegram bot.

Handles /start command and main menu navigation.
Uses Channel-as-Database architecture.
"""

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.enums import ParseMode

from config import settings
from utils.channel_db import save_user_data
from keyboards.builder import (
    get_main_menu_keyboard,
    get_admin_panel_keyboard
)


common_router = Router()


@common_router.message(Command("start"))
async def cmd_start(message: Message, bot: Bot):
    """Handle /start command - greet user and show appropriate menu."""
    
    # Save user data to database channel
    await save_user_data(
        bot,
        settings.DATABASE_CHANNEL_ID,
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name
    )
    
    if message.from_user.id in settings.ADMIN_IDS:
        await message.reply(
            f"👋 Welcome, Admin <b>{message.from_user.full_name}</b>!\n\n"
            f"🔧 Use the admin panel to manage your shop.",
            reply_markup=get_admin_panel_keyboard(),
            parse_mode=ParseMode.HTML
        )
    else:
        await message.reply(
            f"👋 Welcome to <b>{settings.SHOP_NAME}</b>!\n\n"
            f"Browse our categories and find what you need.",
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )


@common_router.callback_query(F.data == "main_menu")
async def main_menu(callback: CallbackQuery):
    """Handle main menu button press."""
    if callback.from_user.id in settings.ADMIN_IDS:
        await callback.message.edit_text(
            f"🔧 Admin Control Panel\n\n"
            f"Welcome, {callback.from_user.full_name}!",
            reply_markup=get_admin_panel_keyboard(),
            parse_mode=ParseMode.HTML
        )
    else:
        await callback.message.edit_text(
            f"🏠 <b>{settings.SHOP_NAME}</b>\n\n"
            f"Welcome to our Digital Shop!",
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
    await callback.answer()


@common_router.callback_query(F.data == "help")
async def help_callback(callback: CallbackQuery):
    """Handle help button press."""
    help_text = (
        "ℹ️ <b>Help</b>\n\n"
        "<b>For Customers:</b>\n"
        "• Browse categories to find products\n"
        "• Select a product to see details and stock\n"
        "• Click 'Buy Now' to start a purchase\n"
        "• Send your payment receipt after making payment\n"
        "• Wait for admin approval to receive your digital item\n\n"
        "<b>Payment Instructions:</b>\n"
        "1. Note the product price\n"
        "2. Make a card-to-card transfer\n"
        "3. Take a screenshot of the receipt\n"
        "4. Send the receipt here\n\n"
        "<b>Commands:</b>\n"
        "/start - Open main menu"
    )
    
    await callback.message.edit_text(
        help_text,
        reply_markup=get_main_menu_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()
