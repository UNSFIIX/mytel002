# Telegram Bot E-Commerce System (Channel-as-Database)

A production-ready Telegram Bot for selling digital goods using **Telegram Channels as the primary database**. No SQL required!

## Architecture

This bot uses a **Channel-as-Database** architecture where:

- **CATALOG_CHANNEL**: Stores the product catalog as a pinned JSON message
- **DATABASE_CHANNEL**: Stores orders, user data, and stock information
- **ADMIN_GROUP**: Admin group for forwarding receipts and managing orders

### Benefits
- No database server required
- Built-in data persistence via Telegram
- Easy to inspect and backup (just view the channel)
- Free and unlimited storage

## Features

- **Dynamic Catalog**: Products loaded from pinned JSON message
- **Time-Based Expiry**: Support for limited-time deals (12-hour, etc.)
- **Order Processing**: Receipt forwarding to admin group with inline buttons
- **Auto-Delivery**: Automatic delivery of digital goods upon approval
- **Stock Management**: Track inventory per product

## Project Structure

```
├── main.py                # Entry point
├── config.py              # Pydantic settings
├── handlers/
│   ├── __init__.py
│   ├── admin.py           # Admin handlers
│   ├── user.py            # User handlers
│   └── common.py          # Common handlers
├── keyboards/
│   ├── __init__.py
│   └── builder.py         # Inline keyboard builders
├── states/
│   ├── __init__.py
│   └── fsm_states.py      # FSM states
├── utils/
│   ├── __init__.py
│   └── channel_db.py      # Channel database utilities
├── .env.example           # Environment variables template
├── .env                   # Your environment variables
├── requirements.txt       # Dependencies
└── README.md              # This file
```

## Setup Instructions

### 1. Create Telegram Channels

1. **Catalog Channel**:
   - Create a new private channel
   - Add your bot as admin with `Post Messages` permission
   - Note the channel ID (e.g., `-1001234567890`)

2. **Database Channel**:
   - Create another private channel
   - Add your bot as admin
   - Note the channel ID

3. **Admin Group**:
   - Create a group for admin operations
   - Add your bot as admin
   - Note the group ID

### 2. Get Channel/Group IDs

Send `/start` to your bot, then forward a message from each channel/group to [@userinfobot](https://t.me/userinfobot) to get the IDs.

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your values:
```env
BOT_TOKEN=your_bot_token
ADMIN_IDS=your_telegram_id
CATALOG_CHANNEL_ID=-100xxxxx
DATABASE_CHANNEL_ID=-100xxxxx
ADMIN_GROUP_ID=-100xxxxx
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Create Catalog

Send a JSON message to your Catalog Channel and pin it:

```json
{
  "categories": [
    {
      "id": "cat_1",
      "title": "AI Subscriptions",
      "parent_id": null,
      "products": [
        {
          "id": "prod_1",
          "title": "ChatGPT Plus",
          "description": "1 month access to ChatGPT Plus",
          "price": 500000,
          "auto_deliver": true,
          "stock_key": "prod_1_stock",
          "expires_at": "2024-12-31T23:59:59"
        }
      ]
    }
  ]
}
```

### 6. Add Stock

Use the admin panel or send to Database Channel:

```json
{
  "type": "stock",
  "key": "prod_1_stock",
  "items": [
    "user1@email.com:password123",
    "user2@email.com:password456"
  ]
}
```

### 7. Run the Bot

```bash
python main.py
```

## User Flow

1. User sends `/start`
2. Browses categories and products
3. Clicks "Buy Now"
4. Sends payment receipt photo
5. Receipt is forwarded to admin group
6. Admin clicks "Approve & Deliver"
7. User receives digital item automatically

## Admin Panel

Access via `/start` if you're in `ADMIN_IDS`:

- **View Catalog**: See current catalog JSON
- **Manage Stock**: Add/view stock levels
- **Order Queue**: View pending orders
- **Statistics**: See order counts and revenue

## Catalog JSON Format

```json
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
          "expires_at": "2024-12-31T23:59:59"
        }
      ]
    }
  ]
}
```

## Tech Stack

- Python 3.10+
- aiogram 3.x (async Telegram Bot framework)
- Pydantic (settings management)
- No database required!

## License

MIT
