"""
FSM states for the Telegram bot.

States are simplified since most data is now stored in channels.
"""

from aiogram.fsm.state import State, StatesGroup


class AdminCatalogStates(StatesGroup):
    """States for catalog editing."""
    waiting_catalog_json = State()


class AdminStockStates(StatesGroup):
    """States for stock management."""
    waiting_stock_input = State()


class UserOrderStates(StatesGroup):
    """States for user order flow."""
    waiting_receipt = State()
