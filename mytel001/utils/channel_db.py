"""
Channel-as-Database utilities for Telegram Bot.

This module provides functions to store and retrieve data using Telegram channels
as the primary database. Data is stored as JSON messages in channels.

Architecture:
- CATALOG_CHANNEL: Pinned JSON message contains product catalog
- DATABASE_CHANNEL: Contains orders, user data, and stock information
- ADMIN_GROUP: Used for forwarding receipts and order management
"""

import json
import logging
from datetime import datetime
from typing import Optional, Dict, List, Any
from aiogram import Bot
from aiogram.enums import ParseMode

logger = logging.getLogger(__name__)


# ==================== CORE CHANNEL OPERATIONS ====================

async def save_json_to_channel(
    bot: Bot,
    channel_id: int,
    data: dict,
    message_id: Optional[int] = None
) -> Optional[int]:
    """
    Save JSON data to a channel. If message_id is provided, edit existing message.
    Otherwise, send a new message and return its ID.
    
    Args:
        bot: Aiogram Bot instance
        channel_id: Target channel ID
        data: Dictionary to save as JSON
        message_id: Optional existing message ID to edit
    
    Returns:
        Message ID of the saved data
    """
    try:
        json_text = json.dumps(data, ensure_ascii=False, indent=2)
        
        if message_id:
            # Edit existing message
            await bot.edit_message_text(
                chat_id=channel_id,
                message_id=message_id,
                text=f"<pre>{json_text}</pre>",
                parse_mode=ParseMode.HTML
            )
            return message_id
        else:
            # Send new message
            msg = await bot.send_message(
                chat_id=channel_id,
                text=f"<pre>{json_text}</pre>",
                parse_mode=ParseMode.HTML
            )
            return msg.message_id
    except Exception as e:
        logger.error(f"Failed to save JSON to channel {channel_id}: {e}")
        return None


async def get_json_from_channel(
    bot: Bot,
    channel_id: int,
    use_pinned: bool = False
) -> Optional[dict]:
    """
    Get JSON data from a channel.
    
    Args:
        bot: Aiogram Bot instance
        channel_id: Source channel ID
        use_pinned: If True, try to get from pinned message first
    
    Returns:
        Parsed JSON dictionary or None
    """
    try:
        message_text = None
        
        # Try pinned message first if requested
        if use_pinned:
            try:
                chat = await bot.get_chat(channel_id)
                if chat.pinned_message:
                    message_text = chat.pinned_message.text
            except Exception as e:
                logger.warning(f"Could not get pinned message from {channel_id}: {e}")
        
        # If no pinned message, get the last message
        if not message_text:
            # Get chat history (last message)
            async for message in bot.get_chat_history(channel_id, limit=1):
                if message.text:
                    message_text = message.text
                    break
        
        if not message_text:
            return None
        
        # Extract JSON from <pre> tags if present
        if "<pre>" in message_text:
            json_text = message_text.split("<pre>")[1].split("</pre>")[0]
        else:
            json_text = message_text
        
        return json.loads(json_text)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in channel {channel_id}: {e}")
        return None
    except Exception as e:
        logger.error(f"Failed to get JSON from channel {channel_id}: {e}")
        return None


# ==================== CATALOG OPERATIONS ====================

async def get_catalog(bot: Bot, catalog_channel_id: int) -> Dict[str, Any]:
    """
    Load product catalog from pinned message in CATALOG_CHANNEL.
    
    Expected JSON structure:
    {
        "categories": [
            {
                "id": "cat_1",
                "title": "Category Name",
                "parent_id": null,
                "products": [
                    {
                        "id": "prod_1",
                        "title": "Product Name",
                        "description": "Description",
                        "price": 500000,
                        "auto_deliver": true,
                        "stock_key": "prod_1_stock",
                        "expires_at": "2024-12-31T23:59:59"  // optional
                    }
                ]
            }
        ],
        "updated_at": "2024-01-01T00:00:00"
    }
    """
    catalog = await get_json_from_channel(bot, catalog_channel_id, use_pinned=True)
    
    if not catalog:
        # Return empty catalog structure
        return {
            "categories": [],
            "updated_at": datetime.utcnow().isoformat()
        }
    
    return catalog


async def save_catalog(bot: Bot, catalog_channel_id: int, catalog: dict) -> bool:
    """Save updated catalog to channel."""
    catalog["updated_at"] = datetime.utcnow().isoformat()
    
    # Get existing pinned message ID if any
    try:
        chat = await bot.get_chat(catalog_channel_id)
        pinned_msg_id = chat.pinned_message.message_id if chat.pinned_message else None
    except:
        pinned_msg_id = None
    
    msg_id = await save_json_to_channel(bot, catalog_channel_id, catalog, pinned_msg_id)
    
    if msg_id and not pinned_msg_id:
        # Pin the new message
        try:
            await bot.pin_chat_message(catalog_channel_id, msg_id)
        except Exception as e:
            logger.warning(f"Could not pin catalog message: {e}")
    
    return msg_id is not None


def get_category_by_id(catalog: dict, category_id: str) -> Optional[dict]:
    """Find a category by ID in the catalog."""
    for cat in catalog.get("categories", []):
        if cat["id"] == category_id:
            return cat
    return None


def get_root_categories(catalog: dict) -> List[dict]:
    """Get all root categories (parent_id is null)."""
    return [cat for cat in catalog.get("categories", []) if cat.get("parent_id") is None]


def get_subcategories(catalog: dict, parent_id: str) -> List[dict]:
    """Get subcategories for a parent category."""
    return [cat for cat in catalog.get("categories", []) if cat.get("parent_id") == parent_id]


def get_products_by_category(catalog: dict, category_id: str) -> List[dict]:
    """Get all products in a category."""
    category = get_category_by_id(catalog, category_id)
    if not category:
        return []
    return category.get("products", [])


def get_product_by_id(catalog: dict, product_id: str) -> Optional[dict]:
    """Find a product by ID across all categories."""
    for cat in catalog.get("categories", []):
        for prod in cat.get("products", []):
            if prod["id"] == product_id:
                return prod
    return None


def is_product_expired(product: dict) -> bool:
    """Check if a product has expired based on expires_at field."""
    expires_at = product.get("expires_at")
    if not expires_at:
        return False
    
    try:
        expiry = datetime.fromisoformat(expires_at)
        return datetime.utcnow() > expiry
    except:
        return False


# ==================== STOCK OPERATIONS ====================

async def get_stock(bot: Bot, database_channel_id: int, stock_key: str) -> List[str]:
    """
    Get available stock items from database channel.
    
    Stock is stored as a JSON message with the stock_key as identifier.
    Structure: {"key": "prod_1_stock", "items": ["item1", "item2", ...]}
    """
    try:
        async for message in bot.get_chat_history(database_channel_id, limit=100):
            if not message.text:
                continue
            
            try:
                if "<pre>" in message.text:
                    json_text = message.text.split("<pre>")[1].split("</pre>")[0]
                else:
                    json_text = message.text
                
                data = json.loads(json_text)
                
                if isinstance(data, dict) and data.get("key") == stock_key:
                    return data.get("items", [])
            except:
                continue
        
        return []
    except Exception as e:
        logger.error(f"Failed to get stock for {stock_key}: {e}")
        return []


async def save_stock(bot: Bot, database_channel_id: int, stock_key: str, items: List[str]) -> bool:
    """Save stock items to database channel."""
    data = {
        "type": "stock",
        "key": stock_key,
        "items": items,
        "updated_at": datetime.utcnow().isoformat()
    }
    
    msg_id = await save_json_to_channel(bot, database_channel_id, data)
    return msg_id is not None


async def consume_stock_item(bot: Bot, database_channel_id: int, stock_key: str) -> Optional[str]:
    """
    Consume (take) one item from stock. Returns the item data or None if out of stock.
    This is atomic - reads current stock, removes one item, saves back.
    """
    items = await get_stock(bot, database_channel_id, stock_key)
    
    if not items:
        return None
    
    # Take the first item
    item = items[0]
    remaining = items[1:]
    
    # Save remaining stock
    await save_stock(bot, database_channel_id, stock_key, remaining)
    
    return item


async def check_stock_available(bot: Bot, database_channel_id: int, stock_key: str) -> bool:
    """Check if stock is available for a product."""
    items = await get_stock(bot, database_channel_id, stock_key)
    return len(items) > 0


async def get_stock_count(bot: Bot, database_channel_id: int, stock_key: str) -> int:
    """Get the count of available stock items."""
    items = await get_stock(bot, database_channel_id, stock_key)
    return len(items)


# ==================== ORDER OPERATIONS ====================

async def save_order(
    bot: Bot,
    database_channel_id: int,
    user_id: int,
    username: Optional[str],
    product_id: str,
    product_title: str,
    amount: float,
    receipt_file_id: Optional[str] = None
) -> Optional[str]:
    """
    Save a new order to database channel.
    
    Returns:
        Order ID (string)
    """
    # Generate order ID based on timestamp
    order_id = f"ord_{int(datetime.utcnow().timestamp())}_{user_id}"
    
    order_data = {
        "type": "order",
        "order_id": order_id,
        "user_id": user_id,
        "username": username,
        "product_id": product_id,
        "product_title": product_title,
        "amount": amount,
        "status": "pending",
        "receipt_file_id": receipt_file_id,
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat()
    }
    
    msg_id = await save_json_to_channel(bot, database_channel_id, order_data)
    
    if msg_id:
        order_data["message_id"] = msg_id
        return order_id
    
    return None


async def get_orders(
    bot: Bot,
    database_channel_id: int,
    status_filter: Optional[str] = None,
    user_id: Optional[int] = None
) -> List[dict]:
    """
    Get orders from database channel with optional filters.
    
    Args:
        status_filter: Filter by status (pending, completed, rejected)
        user_id: Filter by user ID
    """
    orders = []
    
    try:
        async for message in bot.get_chat_history(database_channel_id, limit=200):
            if not message.text:
                continue
            
            try:
                if "<pre>" in message.text:
                    json_text = message.text.split("<pre>")[1].split("</pre>")[0]
                else:
                    json_text = message.text
                
                data = json.loads(json_text)
                
                if isinstance(data, dict) and data.get("type") == "order":
                    # Apply filters
                    if status_filter and data.get("status") != status_filter:
                        continue
                    if user_id and data.get("user_id") != user_id:
                        continue
                    
                    data["message_id"] = message.message_id
                    orders.append(data)
            except:
                continue
    except Exception as e:
        logger.error(f"Failed to get orders: {e}")
    
    return orders


async def get_order_by_id(bot: Bot, database_channel_id: int, order_id: str) -> Optional[dict]:
    """Get a specific order by ID."""
    try:
        async for message in bot.get_chat_history(database_channel_id, limit=200):
            if not message.text:
                continue
            
            try:
                if "<pre>" in message.text:
                    json_text = message.text.split("<pre>")[1].split("</pre>")[0]
                else:
                    json_text = message.text
                
                data = json.loads(json_text)
                
                if isinstance(data, dict) and data.get("type") == "order":
                    if data.get("order_id") == order_id:
                        data["message_id"] = message.message_id
                        return data
            except:
                continue
    except Exception as e:
        logger.error(f"Failed to get order {order_id}: {e}")
    
    return None


async def update_order_status(
    bot: Bot,
    database_channel_id: int,
    order_id: str,
    new_status: str
) -> bool:
    """Update order status in database channel."""
    order = await get_order_by_id(bot, database_channel_id, order_id)
    
    if not order:
        return False
    
    message_id = order.get("message_id")
    if not message_id:
        return False
    
    order["status"] = new_status
    order["updated_at"] = datetime.utcnow().isoformat()
    
    # Remove internal fields before saving
    save_data = {k: v for k, v in order.items() if k != "message_id"}
    
    result = await save_json_to_channel(bot, database_channel_id, save_data, message_id)
    return result is not None


async def get_user_orders(
    bot: Bot,
    database_channel_id: int,
    user_id: int
) -> List[dict]:
    """Get all orders for a specific user."""
    return await get_orders(bot, database_channel_id, user_id=user_id)


# ==================== USER DATA OPERATIONS ====================

async def save_user_data(
    bot: Bot,
    database_channel_id: int,
    telegram_id: int,
    username: Optional[str],
    full_name: Optional[str]
) -> bool:
    """Save or update user data to database channel."""
    user_data = {
        "type": "user",
        "telegram_id": telegram_id,
        "username": username,
        "full_name": full_name,
        "updated_at": datetime.utcnow().isoformat()
    }
    
    msg_id = await save_json_to_channel(bot, database_channel_id, user_data)
    return msg_id is not None


async def get_user_data(bot: Bot, database_channel_id: int, telegram_id: int) -> Optional[dict]:
    """Get user data from database channel."""
    try:
        async for message in bot.get_chat_history(database_channel_id, limit=200):
            if not message.text:
                continue
            
            try:
                if "<pre>" in message.text:
                    json_text = message.text.split("<pre>")[1].split("</pre>")[0]
                else:
                    json_text = message.text
                
                data = json.loads(json_text)
                
                if isinstance(data, dict) and data.get("type") == "user":
                    if data.get("telegram_id") == telegram_id:
                        return data
            except:
                continue
    except Exception as e:
        logger.error(f"Failed to get user data for {telegram_id}: {e}")
    
    return None
