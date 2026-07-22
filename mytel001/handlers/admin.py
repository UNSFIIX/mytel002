"""
Admin handlers for the Telegram bot.

Handles catalog management, stock management, and order processing.
Uses Channel-as-Database architecture.

Catalog is managed by editing the pinned JSON message in CATALOG_CHANNEL.
Orders are managed via inline buttons in ADMIN_GROUP.
"""

import json
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Filter
from aiogram.fsm.context import FSMContext
from aiogram.enums import ParseMode
from datetime import datetime

from config import settings
from utils.channel_db import (
    get_catalog,
    save_catalog,
    get_stock,
    save_stock,
    consume_stock_item,
    get_stock_count,
    get_orders,
    get_order_by_id,
    update_order_status
)
from states.fsm_states import AdminCatalogStates, AdminStockStates
from keyboards.builder import (
    get_admin_panel_keyboard,
    get_catalog_view_keyboard,
    get_stock_management_keyboard,
    get_order_action_keyboard,
    get_back_to_main_keyboard
)


class IsAdmin(Filter):
    """Filter to check if user is admin."""
    async def __call__(self, message: Message) -> bool:
        return message.from_user.id in settings.ADMIN_IDS
    
    async def __call__(self, callback: CallbackQuery) -> bool:
        return callback.from_user.id in settings.ADMIN_IDS


admin_router = Router()


# ==================== ADMIN PANEL ====================

@admin_router.callback_query(F.data == "admin_panel")
async def admin_panel(callback: CallbackQuery):
    """Show admin control panel."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    await callback.message.edit_text(
        "🔧 <b>Admin Control Panel</b>\n\n"
        "Select an option to manage your shop:",
        reply_markup=get_admin_panel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


# ==================== CATALOG MANAGEMENT ====================

@admin_router.callback_query(F.data == "admin_catalog")
async def admin_catalog(callback: CallbackQuery, bot: Bot):
    """Show catalog management options."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    categories = catalog.get("categories", [])
    
    text = (
        f"📁 <b>Catalog Management</b>\n\n"
        f"Total categories: {len(categories)}\n"
        f"Last updated: {catalog.get('updated_at', 'N/A')}\n\n"
        f"To edit the catalog, modify the pinned JSON message in the catalog channel."
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_catalog_view_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@admin_router.callback_query(F.data == "admin_edit_catalog")
async def admin_edit_catalog_start(callback: CallbackQuery, state: FSMContext):
    """Start catalog editing flow."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    await state.set_state(AdminCatalogStates.waiting_catalog_json)
    
    await callback.message.edit_text(
        "📝 <b>Edit Catalog</b>\n\n"
        "Send me the complete catalog JSON.\n\n"
        "Format:\n"
        "<pre>{\n"
        "  \"categories\": [\n"
        "    {\n"
        "      \"id\": \"cat_1\",\n"
        "      \"title\": \"Category Name\",\n"
        "      \"parent_id\": null,\n"
        "      \"products\": [\n"
        "        {\n"
        "          \"id\": \"prod_1\",\n"
        "          \"title\": \"Product Name\",\n"
        "          \"description\": \"Description\",\n"
        "          \"price\": 500000,\n"
        "          \"auto_deliver\": true,\n"
        "          \"stock_key\": \"prod_1_stock\"\n"
        "        }\n"
        "      ]\n"
        "    }\n"
        "  ]\n"
        "}</pre>\n\n"
        "⚠️ Make sure the JSON is valid!",
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@admin_router.message(AdminCatalogStates.waiting_catalog_json)
async def admin_edit_catalog_process(message: Message, state: FSMContext, bot: Bot):
    """Process catalog JSON from admin."""
    if message.from_user.id not in settings.ADMIN_IDS:
        return
    
    try:
        # Try to parse the JSON
        catalog = json.loads(message.text)
        
        # Validate basic structure
        if "categories" not in catalog:
            await message.reply(
                "❌ Invalid JSON structure. Must contain 'categories' key.",
                parse_mode=ParseMode.HTML
            )
            return
        
        # Save to catalog channel
        success = await save_catalog(bot, settings.CATALOG_CHANNEL_ID, catalog)
        
        if success:
            await state.clear()
            await message.reply(
                "✅ Catalog updated successfully!",
                reply_markup=get_back_to_main_keyboard(),
                parse_mode=ParseMode.HTML
            )
        else:
            await message.reply(
                "❌ Failed to save catalog. Check bot permissions.",
                parse_mode=ParseMode.HTML
            )
    
    except json.JSONDecodeError as e:
        await message.reply(
            f"❌ Invalid JSON: {e}\n\nPlease send valid JSON.",
            parse_mode=ParseMode.HTML
        )


@admin_router.callback_query(F.data == "admin_refresh")
async def admin_refresh_catalog(callback: CallbackQuery, bot: Bot):
    """Refresh and display current catalog."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    
    text = (
        f"🔄 <b>Current Catalog</b>\n\n"
        f"<pre>{json.dumps(catalog, ensure_ascii=False, indent=2)}</pre>"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_admin_panel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


# ==================== STOCK MANAGEMENT ====================

@admin_router.callback_query(F.data == "admin_stock")
async def admin_stock(callback: CallbackQuery, bot: Bot):
    """Show stock management options."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    
    text = "📦 <b>Stock Management</b>\n\n"
    text += "Current stock levels:\n\n"
    
    for category in catalog.get("categories", []):
        for product in category.get("products", []):
            stock_key = product.get("stock_key", product.get("id"))
            stock = await get_stock_count(bot, settings.DATABASE_CHANNEL_ID, stock_key)
            text += f"• {product.get('title', 'Unknown')}: {stock} items\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stock_management_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@admin_router.callback_query(F.data == "admin_add_stock")
async def admin_add_stock_start(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Start stock addition flow."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    
    text = "➕ <b>Add Stock</b>\n\n"
    text += "Available products:\n\n"
    
    for category in catalog.get("categories", []):
        for product in category.get("products", []):
            stock_key = product.get("stock_key", product.get("id"))
            stock = await get_stock_count(bot, settings.DATABASE_CHANNEL_ID, stock_key)
            text += f"• {product.get('title', 'Unknown')} (ID: {product.get('id')})\n"
    
    text += "\nSend me in format:\n<code>product_id: item1\\nitem2\\nitem3</code>"
    
    await state.set_state(AdminStockStates.waiting_stock_input)
    
    await callback.message.edit_text(
        text,
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@admin_router.message(AdminStockStates.waiting_stock_input)
async def admin_add_stock_process(message: Message, state: FSMContext, bot: Bot):
    """Process stock addition."""
    if message.from_user.id not in settings.ADMIN_IDS:
        return
    
    try:
        # Parse input: product_id:item1\nitem2\nitem3
        lines = message.text.strip().split("\n")
        first_line = lines[0]
        
        if ":" not in first_line:
            await message.reply(
                "❌ Invalid format. Use: <code>product_id: item1\\nitem2\\nitem3</code>",
                parse_mode=ParseMode.HTML
            )
            return
        
        product_id, first_item = first_line.split(":", 1)
        product_id = product_id.strip()
        first_item = first_item.strip()
        
        # Collect all items
        items = [first_item] if first_item else []
        for line in lines[1:]:
            item = line.strip()
            if item:
                items.append(item)
        
        if not items:
            await message.reply("❌ No items provided.")
            return
        
        # Get current stock
        stock_key = product_id
        current_stock = await get_stock(bot, settings.DATABASE_CHANNEL_ID, stock_key)
        
        # Add new items
        updated_stock = current_stock + items
        
        # Save updated stock
        success = await save_stock(bot, settings.DATABASE_CHANNEL_ID, stock_key, updated_stock)
        
        if success:
            await state.clear()
            await message.reply(
                f"✅ Added {len(items)} items to stock for product {product_id}.\n"
                f"Total stock: {len(updated_stock)} items",
                reply_markup=get_back_to_main_keyboard(),
                parse_mode=ParseMode.HTML
            )
        else:
            await message.reply(
                "❌ Failed to save stock. Check bot permissions.",
                parse_mode=ParseMode.HTML
            )
    
    except Exception as e:
        await message.reply(
            f"❌ Error: {e}\n\nPlease use format: <code>product_id: item1\\nitem2\\nitem3</code>",
            parse_mode=ParseMode.HTML
        )


@admin_router.callback_query(F.data == "admin_view_stock")
async def admin_view_stock(callback: CallbackQuery, bot: Bot):
    """View detailed stock for all products."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    
    text = "📊 <b>Detailed Stock View</b>\n\n"
    
    for category in catalog.get("categories", []):
        text += f"\n📁 <b>{category.get('title', 'Unknown')}</b>\n"
        
        for product in category.get("products", []):
            stock_key = product.get("stock_key", product.get("id"))
            items = await get_stock(bot, settings.DATABASE_CHANNEL_ID, stock_key)
            
            text += f"\n📦 {product.get('title', 'Unknown')}:\n"
            text += f"   Stock: {len(items)} items\n"
            
            if items:
                # Show first 3 items as preview
                preview = items[:3]
                for item in preview:
                    text += f"   • <code>{item}</code>\n"
                if len(items) > 3:
                    text += f"   ... and {len(items) - 3} more\n"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_stock_management_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


# ==================== ORDER MANAGEMENT ====================

@admin_router.callback_query(F.data == "admin_orders")
async def admin_orders(callback: CallbackQuery, bot: Bot):
    """Show pending orders."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    orders = await get_orders(bot, settings.DATABASE_CHANNEL_ID, status_filter="pending")
    
    if not orders:
        await callback.message.edit_text(
            "📋 <b>Order Queue</b>\n\nNo pending orders.",
            reply_markup=get_admin_panel_keyboard(),
            parse_mode=ParseMode.HTML
        )
    else:
        text = f"📋 <b>Order Queue</b> ({len(orders)} pending)\n\n"
        for order in orders[:10]:  # Show last 10
            user_info = f"@{order.get('username')}" if order.get('username') else f"ID: {order.get('user_id')}"
            text += (
                f"🆔 {order.get('order_id', 'Unknown')}\n"
                f"👤 {user_info}\n"
                f"📦 {order.get('product_title', 'N/A')}\n"
                f"💰 {order.get('amount', 0):,.0f} {settings.CURRENCY}\n"
                f"📅 {order.get('created_at', 'N/A')}\n\n"
            )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_admin_panel_keyboard(),
            parse_mode=ParseMode.HTML
        )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("approve_order_"))
async def admin_approve_order(callback: CallbackQuery, bot: Bot):
    """Approve an order and deliver digital goods."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    order_id = callback.data.replace("approve_order_", "")
    
    # Get order details
    order = await get_order_by_id(bot, settings.DATABASE_CHANNEL_ID, order_id)
    
    if not order:
        await callback.answer("Order not found!", show_alert=True)
        return
    
    if order.get("status") != "pending":
        await callback.answer("Order already processed!", show_alert=True)
        return
    
    product_id = order.get("product_id")
    user_id = order.get("user_id")
    
    # Consume stock item
    item = await consume_stock_item(bot, settings.DATABASE_CHANNEL_ID, product_id)
    
    if not item:
        await callback.answer("No stock available!", show_alert=True)
        return
    
    # Update order status
    await update_order_status(bot, settings.DATABASE_CHANNEL_ID, order_id, "completed")
    
    # Send delivery to user
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                f"✅ <b>Order {order_id} Approved!</b>\n\n"
                f"📦 Product: {order.get('product_title', 'Unknown')}\n\n"
                f"🔑 <b>Your digital item:</b>\n"
                f"<code>{item}</code>\n\n"
                f"Thank you for your purchase!"
            ),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        print(f"Failed to send delivery to user {user_id}: {e}")
    
    # Update admin message
    await callback.message.edit_text(
        f"✅ Order {order_id} approved and delivered!\n\n"
        f"📦 Delivered: <code>{item}</code>",
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("reject_order_"))
async def admin_reject_order(callback: CallbackQuery, bot: Bot):
    """Reject an order."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    order_id = callback.data.replace("reject_order_", "")
    
    # Get order details
    order = await get_order_by_id(bot, settings.DATABASE_CHANNEL_ID, order_id)
    
    if not order:
        await callback.answer("Order not found!", show_alert=True)
        return
    
    if order.get("status") != "pending":
        await callback.answer("Order already processed!", show_alert=True)
        return
    
    user_id = order.get("user_id")
    
    # Update order status
    await update_order_status(bot, settings.DATABASE_CHANNEL_ID, order_id, "rejected")
    
    # Notify user
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                f"❌ <b>Order {order_id} Rejected</b>\n\n"
                f"Your order has been rejected. Please contact support for more information."
            ),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        print(f"Failed to notify user {user_id}: {e}")
    
    # Update admin message
    await callback.message.edit_text(
        f"❌ Order {order_id} rejected.",
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


# ==================== STATISTICS ====================

@admin_router.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery, bot: Bot):
    """Show shop statistics."""
    if callback.from_user.id not in settings.ADMIN_IDS:
        return
    
    # Get all orders
    all_orders = await get_orders(bot, settings.DATABASE_CHANNEL_ID)
    
    pending = sum(1 for o in all_orders if o.get("status") == "pending")
    completed = sum(1 for o in all_orders if o.get("status") == "completed")
    rejected = sum(1 for o in all_orders if o.get("status") == "rejected")
    total_revenue = sum(o.get("amount", 0) for o in all_orders if o.get("status") == "completed")
    
    # Get catalog stats
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    total_products = sum(
        len(cat.get("products", []))
        for cat in catalog.get("categories", [])
    )
    
    text = (
        f"📊 <b>Statistics</b>\n\n"
        f"📦 Products: {total_products}\n"
        f"📋 Total Orders: {len(all_orders)}\n"
        f"⏳ Pending: {pending}\n"
        f"✅ Completed: {completed}\n"
        f"❌ Rejected: {rejected}\n\n"
        f"💰 Total Revenue: {total_revenue:,.0f} {settings.CURRENCY}"
    )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_admin_panel_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


# ==================== ADMIN GROUP MESSAGE HANDLER ====================

@admin_router.message(F.chat.id == settings.ADMIN_GROUP_ID)
async def admin_group_message(message: Message, bot: Bot):
    """
    Handle messages in admin group.
    This allows admins to forward receipts and get order info.
    """
    # Only process forwarded messages (receipts)
    if message.forward_from or message.forward_sender_name:
        # This is a forwarded receipt
        await message.reply(
            "📸 Receipt received. Use the inline buttons to process this order.",
            parse_mode=ParseMode.HTML
        )
