"""
Keyboard builders for the Telegram bot.

All keyboards now work with JSON dictionaries from the channel database
instead of SQLAlchemy model instances.
"""

from typing import List, Optional, Dict, Any
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main menu keyboard for users."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🛒 Browse Shop", callback_data="shop"),
        InlineKeyboardButton(text="📦 My Orders", callback_data="my_orders")
    )
    builder.row(
        InlineKeyboardButton(text="ℹ️ Help", callback_data="help")
    )
    return builder.as_markup()


def get_admin_panel_keyboard() -> InlineKeyboardMarkup:
    """Admin control panel keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📁 View Catalog", callback_data="admin_catalog"),
        InlineKeyboardButton(text="📦 Manage Stock", callback_data="admin_stock")
    )
    builder.row(
        InlineKeyboardButton(text="📋 Order Queue", callback_data="admin_orders"),
        InlineKeyboardButton(text="📊 Statistics", callback_data="admin_stats")
    )
    builder.row(
        InlineKeyboardButton(text="🔄 Refresh Catalog", callback_data="admin_refresh"),
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")
    )
    return builder.as_markup()


def get_catalog_view_keyboard() -> InlineKeyboardMarkup:
    """Admin view of catalog structure."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📝 Edit Catalog JSON", callback_data="admin_edit_catalog")
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="admin_panel")
    )
    return builder.as_markup()


def get_stock_management_keyboard() -> InlineKeyboardMarkup:
    """Admin stock management keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="➕ Add Stock", callback_data="admin_add_stock"),
        InlineKeyboardButton(text="📊 View Stock", callback_data="admin_view_stock")
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="admin_panel")
    )
    return builder.as_markup()


def get_categories_keyboard(
    categories: List[Dict[str, Any]],
    back_callback: str = "admin_panel"
) -> InlineKeyboardMarkup:
    """Keyboard showing categories for admin."""
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        builder.row(
            InlineKeyboardButton(
                text=f"📁 {category.get('title', 'Unknown')}",
                callback_data=f"admin_cat_{category.get('id', '')}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data=back_callback)
    )
    
    return builder.as_markup()


def get_category_detail_keyboard(category_id: str) -> InlineKeyboardMarkup:
    """Keyboard for category detail view."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📦 View Products", callback_data=f"admin_cat_products_{category_id}")
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Back to Categories", callback_data="admin_catalog")
    )
    return builder.as_markup()


def get_products_keyboard(
    products: List[Dict[str, Any]],
    category_id: str,
    stock_counts: Dict[str, int] = None
) -> InlineKeyboardMarkup:
    """Keyboard showing products in a category."""
    builder = InlineKeyboardBuilder()
    stock_counts = stock_counts or {}
    
    for product in products:
        stock = stock_counts.get(product.get("id", ""), 0)
        builder.row(
            InlineKeyboardButton(
                text=f"📦 {product.get('title', 'Unknown')} ({stock} in stock)",
                callback_data=f"admin_prod_{product.get('id', '')}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data=f"admin_cat_{category_id}")
    )
    
    return builder.as_markup()


def get_product_detail_keyboard(product_id: str) -> InlineKeyboardMarkup:
    """Keyboard for product detail view."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="➕ Add Stock", callback_data=f"admin_prod_stock_{product_id}"),
        InlineKeyboardButton(text="📊 View Stock", callback_data=f"admin_prod_view_stock_{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Back to Products", callback_data="admin_products")
    )
    return builder.as_markup()


def get_shop_categories_keyboard(categories: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """User shop categories browser."""
    builder = InlineKeyboardBuilder()
    
    for category in categories:
        builder.row(
            InlineKeyboardButton(
                text=f"📁 {category.get('title', 'Unknown')}",
                callback_data=f"shop_cat_{category.get('id', '')}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_shop_category_keyboard(
    subcategories: List[Dict[str, Any]],
    products: List[Dict[str, Any]],
    parent_id: Optional[str] = None,
    stock_counts: Dict[str, int] = None
) -> InlineKeyboardMarkup:
    """User shop category view with subcategories and products."""
    builder = InlineKeyboardBuilder()
    stock_counts = stock_counts or {}
    
    for subcat in subcategories:
        builder.row(
            InlineKeyboardButton(
                text=f"📁 {subcat.get('title', 'Unknown')}",
                callback_data=f"shop_cat_{subcat.get('id', '')}"
            )
        )
    
    for product in products:
        stock = stock_counts.get(product.get("id", ""), 0)
        price = product.get("price", 0)
        builder.row(
            InlineKeyboardButton(
                text=f"🛒 {product.get('title', 'Unknown')} - {price:,.0f} IRT ({stock} available)",
                callback_data=f"shop_prod_{product.get('id', '')}"
            )
        )
    
    if parent_id:
        builder.row(
            InlineKeyboardButton(text="⬅️ Back", callback_data=f"shop_cat_{parent_id}")
        )
    else:
        builder.row(
            InlineKeyboardButton(text="⬅️ Back to Shop", callback_data="shop")
        )
    
    return builder.as_markup()


def get_product_purchase_keyboard(product_id: str) -> InlineKeyboardMarkup:
    """Product purchase keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="💳 Buy Now", callback_data=f"buy_{product_id}")
    )
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="shop")
    )
    return builder.as_markup()


def get_confirm_keyboard(action: str, item_id: str) -> InlineKeyboardMarkup:
    """Confirmation keyboard for destructive actions."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Confirm", callback_data=f"confirm_{action}_{item_id}"),
        InlineKeyboardButton(text="❌ Cancel", callback_data=f"cancel_{action}_{item_id}")
    )
    return builder.as_markup()


def get_order_action_keyboard(order_id: str) -> InlineKeyboardMarkup:
    """Order action keyboard for admin (approve/reject)."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Approve & Deliver", callback_data=f"approve_order_{order_id}"),
        InlineKeyboardButton(text="❌ Reject", callback_data=f"reject_order_{order_id}")
    )
    return builder.as_markup()


def get_orders_keyboard(orders: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """Admin orders list keyboard."""
    builder = InlineKeyboardBuilder()
    
    for order in orders:
        status_emoji = {
            "pending": "⏳",
            "completed": "✅",
            "rejected": "❌"
        }.get(order.get("status", ""), "❓")
        
        product_title = order.get("product_title", "N/A")
        order_id = order.get("order_id", "")
        
        builder.row(
            InlineKeyboardButton(
                text=f"{status_emoji} {order_id} - {product_title}",
                callback_data=f"admin_order_{order_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="⬅️ Back", callback_data="admin_panel")
    )
    
    return builder.as_markup()


def get_user_orders_keyboard(orders: List[Dict[str, Any]]) -> InlineKeyboardMarkup:
    """User orders list keyboard."""
    builder = InlineKeyboardBuilder()
    
    for order in orders:
        status_emoji = {
            "pending": "⏳",
            "completed": "✅",
            "rejected": "❌"
        }.get(order.get("status", ""), "❓")
        
        product_title = order.get("product_title", "N/A")
        order_id = order.get("order_id", "")
        
        builder.row(
            InlineKeyboardButton(
                text=f"{status_emoji} {order_id} - {product_title}",
                callback_data=f"order_detail_{order_id}"
            )
        )
    
    builder.row(
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")
    )
    
    return builder.as_markup()


def get_back_to_main_keyboard() -> InlineKeyboardMarkup:
    """Simple back to main menu keyboard."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="🏠 Main Menu", callback_data="main_menu")
    )
    return builder.as_markup()
