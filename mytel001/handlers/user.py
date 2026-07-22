"""
User handlers for the Telegram bot.

Handles shop browsing, product viewing, and order placement.
Uses Channel-as-Database architecture.
"""

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.enums import ParseMode
from datetime import datetime

from config import settings
from utils.channel_db import (
    get_catalog,
    get_root_categories,
    get_subcategories,
    get_products_by_category,
    get_category_by_id,
    get_product_by_id,
    is_product_expired,
    get_stock_count,
    save_order,
    get_user_orders,
    get_order_by_id
)
from states.fsm_states import UserOrderStates
from keyboards.builder import (
    get_main_menu_keyboard,
    get_shop_categories_keyboard,
    get_shop_category_keyboard,
    get_product_purchase_keyboard,
    get_back_to_main_keyboard,
    get_user_orders_keyboard
)


user_router = Router()


@user_router.callback_query(F.data == "shop")
async def shop_main(callback: CallbackQuery, bot: Bot):
    """Show shop main page with root categories."""
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    categories = get_root_categories(catalog)
    
    if not categories:
        await callback.message.edit_text(
            "🛒 <b>Shop</b>\n\nNo categories available yet. Check back later!",
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
    else:
        await callback.message.edit_text(
            "🛒 <b>Welcome to our Shop!</b>\n\n"
            "Select a category to browse:",
            reply_markup=get_shop_categories_keyboard(categories),
            parse_mode=ParseMode.HTML
        )
    await callback.answer()


@user_router.callback_query(F.data.startswith("shop_cat_"))
async def shop_category(callback: CallbackQuery, bot: Bot):
    """Show category contents (subcategories and products)."""
    category_id = callback.data.split("_")[-1]
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    category = get_category_by_id(catalog, category_id)
    
    if not category:
        await callback.answer("Category not found!", show_alert=True)
        return
    
    subcategories = get_subcategories(catalog, category_id)
    products = get_products_by_category(catalog, category_id)
    parent_id = category.get("parent_id")
    
    # Get stock counts for products
    stock_counts = {}
    for product in products:
        if not is_product_expired(product):
            stock_key = product.get("stock_key", product.get("id"))
            stock_counts[product["id"]] = await get_stock_count(
                bot, settings.DATABASE_CHANNEL_ID, stock_key
            )
    
    # Filter out expired products
    products = [p for p in products if not is_product_expired(p)]
    
    text = f"📁 <b>{category.get('title', 'Unknown')}</b>\n\n"
    
    if not subcategories and not products:
        text += "This category is empty."
    
    await callback.message.edit_text(
        text,
        reply_markup=get_shop_category_keyboard(
            subcategories, products, parent_id, stock_counts
        ),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@user_router.callback_query(F.data.startswith("shop_prod_"))
async def shop_product(callback: CallbackQuery, bot: Bot):
    """Show product details."""
    product_id = callback.data.split("_")[-1]
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    product = get_product_by_id(catalog, product_id)
    
    if not product or is_product_expired(product):
        await callback.answer("Product not found!", show_alert=True)
        return
    
    stock_key = product.get("stock_key", product_id)
    stock = await get_stock_count(bot, settings.DATABASE_CHANNEL_ID, stock_key)
    
    text = (
        f"🛒 <b>{product.get('title', 'Unknown')}</b>\n\n"
        f"💰 <b>Price:</b> {product.get('price', 0):,.0f} {settings.CURRENCY}\n"
        f"📝 <b>Description:</b>\n{product.get('description', 'No description')}\n\n"
        f"📦 <b>Stock:</b> {stock} available\n"
    )
    
    if stock == 0:
        text += "\n⚠️ <i>This product is currently out of stock.</i>"
    
    await callback.message.edit_text(
        text,
        reply_markup=get_product_purchase_keyboard(product_id) if stock > 0 else get_back_to_main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@user_router.callback_query(F.data.startswith("buy_"))
async def buy_product_start(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Start the purchase flow."""
    product_id = callback.data.split("_")[-1]
    
    catalog = await get_catalog(bot, settings.CATALOG_CHANNEL_ID)
    product = get_product_by_id(catalog, product_id)
    
    if not product or is_product_expired(product):
        await callback.answer("Product not found!", show_alert=True)
        return
    
    stock_key = product.get("stock_key", product_id)
    stock = await get_stock_count(bot, settings.DATABASE_CHANNEL_ID, stock_key)
    
    if stock == 0:
        await callback.answer("Out of stock!", show_alert=True)
        return
    
    await state.update_data(
        product_id=product_id,
        product_title=product.get("title"),
        product_price=product.get("price")
    )
    await state.set_state(UserOrderStates.waiting_receipt)
    
    await callback.message.edit_text(
        f"💳 <b>Purchase: {product.get('title', 'Unknown')}</b>\n\n"
        f"💰 Amount: <b>{product.get('price', 0):,.0f} {settings.CURRENCY}</b>\n\n"
        f"📸 Please send me your payment receipt image.\n\n"
        f"<i>After admin approval, your digital item will be delivered automatically.</i>",
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@user_router.message(UserOrderStates.waiting_receipt, F.photo)
async def process_receipt(message: Message, state: FSMContext, bot: Bot):
    """Process payment receipt from user."""
    data = await state.get_data()
    product_id = data.get("product_id")
    product_title = data.get("product_title")
    product_price = data.get("product_price")
    
    # Get the largest photo (best quality)
    receipt_file_id = message.photo[-1].file_id
    
    # Save order to database channel
    order_id = await save_order(
        bot,
        settings.DATABASE_CHANNEL_ID,
        user_id=message.from_user.id,
        username=message.from_user.username,
        product_id=product_id,
        product_title=product_title,
        amount=product_price,
        receipt_file_id=receipt_file_id
    )
    
    if not order_id:
        await message.reply(
            "❌ Failed to create order. Please try again.",
            reply_markup=get_back_to_main_keyboard()
        )
        await state.clear()
        return
    
    await state.clear()
    
    # Notify user
    await message.reply(
        f"✅ <b>Order {order_id} Submitted!</b>\n\n"
        f"📦 Product: {product_title}\n"
        f"💰 Amount: {product_price:,.0f} {settings.CURRENCY}\n\n"
        f"⏳ Your order is pending approval.\n"
        f"You will be notified once it's processed.",
        reply_markup=get_back_to_main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    
    # Forward receipt to admin group with action buttons
    try:
        user_info = f"@{message.from_user.username}" if message.from_user.username else f"ID: {message.from_user.id}"
        
        # Forward the receipt photo
        forwarded = await bot.forward_message(
            chat_id=settings.ADMIN_GROUP_ID,
            from_chat_id=message.chat.id,
            message_id=message.message_id
        )
        
        # Send order info with action buttons
        from keyboards.builder import get_order_action_keyboard
        
        order_text = (
            f"🔔 <b>New Order {order_id}</b>\n\n"
            f"👤 User: {user_info}\n"
            f"📦 Product: {product_title}\n"
            f"💰 Amount: {product_price:,.0f} {settings.CURRENCY}\n"
            f"📅 {message.date.strftime('%Y-%m-%d %H:%M')}\n\n"
            f"⬇️ Actions:"
        )
        
        await bot.send_message(
            chat_id=settings.ADMIN_GROUP_ID,
            text=order_text,
            reply_markup=get_order_action_keyboard(order_id),
            parse_mode=ParseMode.HTML
        )
    except Exception as e:
        print(f"Failed to forward receipt to admin group: {e}")


@user_router.message(UserOrderStates.waiting_receipt)
async def process_receipt_invalid(message: Message):
    """Handle invalid receipt input."""
    await message.reply(
        "📸 Please send a photo of your payment receipt.",
        parse_mode=ParseMode.HTML
    )


@user_router.callback_query(F.data == "my_orders")
async def my_orders(callback: CallbackQuery, bot: Bot):
    """Show user's orders."""
    orders = await get_user_orders(bot, settings.DATABASE_CHANNEL_ID, callback.from_user.id)
    
    if not orders:
        await callback.message.edit_text(
            "📦 <b>My Orders</b>\n\nYou haven't placed any orders yet.",
            reply_markup=get_main_menu_keyboard(),
            parse_mode=ParseMode.HTML
        )
    else:
        text = "📦 <b>My Orders</b>\n\n"
        await callback.message.edit_text(
            text,
            reply_markup=get_user_orders_keyboard(orders),
            parse_mode=ParseMode.HTML
        )
    await callback.answer()


@user_router.callback_query(F.data.startswith("order_detail_"))
async def order_detail(callback: CallbackQuery, bot: Bot):
    """Show order details."""
    order_id = callback.data.replace("order_detail_", "")
    
    order = await get_order_by_id(bot, settings.DATABASE_CHANNEL_ID, order_id)
    
    if not order or order.get("user_id") != callback.from_user.id:
        await callback.answer("Order not found!", show_alert=True)
        return
    
    status_text = {
        "pending": "⏳ Pending Approval",
        "completed": "✅ Completed",
        "rejected": "❌ Rejected"
    }.get(order.get("status", ""), order.get("status", "Unknown"))
    
    text = (
        f"🆔 <b>Order {order.get('order_id', 'Unknown')}</b>\n\n"
        f"📦 Product: {order.get('product_title', 'N/A')}\n"
        f"💰 Amount: {order.get('amount', 0):,.0f} {settings.CURRENCY}\n"
        f"📊 Status: {status_text}\n"
        f"📅 Created: {order.get('created_at', 'N/A')}\n"
    )
    
    if order.get("status") == "completed" and order.get("digital_item"):
        text += (
            f"\n🔑 <b>Your Digital Item:</b>\n"
            f"<code>{order.get('digital_item')}</code>"
        )
    
    await callback.message.edit_text(
        text,
        reply_markup=get_back_to_main_keyboard(),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()
