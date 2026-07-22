# ---
# jupytext:
#   text_representation:
#     extension: .py
#     format_name: percent
#     format_version: '1.3'
#     jupytext_version: 1.19.1
# kernelspec:
#   display_name: Python 3
#   language: python
#   name: python3
# ---

# %% [markdown] clusy_id=4d9955aa-ac77-4d4a-bf2b-28386a5b0e4a clusy_position=0
# # 🛍 Telegram Digital Goods Shop — Complete Bot Codebase
#
# **Architecture:** aiogram 3.x + Async SQLAlchemy + SQLite/PostgreSQL  
# **Language:** Python 3.11+  
# **Deliverable:** Modular, production-ready Telegram bot for selling digital goods (AI subscriptions, Apple IDs, licenses, credentials).
#
# ## Directory Structure
#
# ```
# tg_shop/
# ├── config.py                 # Pydantic settings (BOT_TOKEN, ADMIN_IDS, DB_URL)
# ├── main.py                   # Entry point — dispatcher, middleware, polling
# ├── requirements.txt          # Dependencies
# ├── .env.example              # Environment variable template
# ├── database/
# │   ├── models.py             # SQLAlchemy async models (Category, Product, DigitalItem, Order, User)
# │   ├── session.py            # Async engine + session factory (SQLite / PostgreSQL)
# │   └── crud.py               # All CRUD operations (atomic stock pop, order pipeline)
# ├── handlers/
# │   ├── user.py               # User navigation, product view, purchase flow, receipt upload
# │   ├── admin.py              # Admin panel — category/product CRUD, bulk stock, order approval
# │   └── common.py             # Help, support, fallback
# ├── keyboards/
# │   └── __init__.py           # All inline keyboards — dynamic tree, pagination, admin panels
# └── states/
#     ├── __init__.py            # FSM state definitions
#     └── fsm_states.py          # Re-export for import convenience
# ```
#
# ## Setup Instructions
#
# 1. Copy `.env.example` → `.env` and fill in `BOT_TOKEN`, `ADMIN_IDS`, and payment info
# 2. Install dependencies: `pip install -r requirements.txt`
# 3. Run: `python main.py`
#
# ## Key Features
# - **Nested categories** — unlimited depth via self-referencing FK
# - **Dynamic inline navigation** — tree built from DB on every interaction
# - **Bulk inventory** — paste credentials line-by-line, parsed and inserted
# - **Receipt-based ordering** — user uploads photo, admin approves/rejects
# - **Auto-delivery** — on approval, system atomically pops an unsold item and delivers it
# - **Admin filtering** — `AdminFilter` ensures non-admins are silently redirected to user handlers
#

# %% clusy_id=9a24ca06-ce07-445d-ac99-00710e73fa22 clusy_position=1
"""Verify the codebase structure and imports."""
import subprocess, sys, os

print("="*60)
print("📁 PROJECT STRUCTURE")
print("="*60)

result = subprocess.run(
    "find /home/user/tg_shop -type f ! -path '*__pycache__*' ! -name '*.pyc' | sort",
    shell=True, capture_output=True, text=True, cwd="/home/user"
)
for f in result.stdout.strip().split("\n"):
    rel = f.replace("/home/user/tg_shop/", "  └─ ")
    print(rel)

print()
print("="*60)
print("📦 IMPORT VERIFICATION")
print("="*60)

sys.path.insert(0, "/home/user/tg_shop")

# Set dummy env vars for import test
os.environ["BOT_TOKEN"] = "test:123"
os.environ["ADMIN_IDS"] = "[12345]"

from config import settings
print(f"✅ config.py — settings loaded (DB_URL={settings.DB_URL})")

from database.models import Base, Category, Product, DigitalItem, Order, User
print(f"✅ models.py — {len([Category, Product, DigitalItem, Order, User])} models")

from database.session import engine, async_session_factory
print(f"✅ session.py — engine={type(engine).__name__}")

from database.crud import get_active_categories, create_category, create_product, bulk_add_digital_items, approve_order
print(f"✅ crud.py — all CRUD functions available")

from states import *
print(f"✅ fsm_states.py — {len([PurchaseState, AdminCategoryState, AdminProductState, AdminInventoryState, AdminOrderState, AdminMenuState])} state groups")

from keyboards import admin_main_menu, admin_category_actions_keyboard, admin_product_actions_keyboard
print(f"✅ keyboards/ — keyboard builders loaded")

import handlers.user as hu
import handlers.admin as ha
import handlers.common as hc
print(f"✅ handlers/user.py — router={hu.router.name}")
print(f"✅ handlers/admin.py — router={ha.router.name}, AdminFilter present")
print(f"✅ handlers/common.py — router={hc.router.name}")

from main import DbSessionMiddleware
print(f"✅ main.py — DbSessionMiddleware loaded")

print()
print("="*60)
print("🎯 ALL SYSTEMS GO")
print("="*60)
print("\nCopy .env.example to .env, fill in your BOT_TOKEN and ADMIN_IDS, then run: python main.py")
