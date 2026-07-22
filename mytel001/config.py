from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    # Bot Configuration
    BOT_TOKEN: str = Field(..., description="Telegram Bot API token")
    
    # Admin Configuration
    ADMIN_IDS: List[int] = Field(default=[], description="List of admin Telegram user IDs")
    
    # Channel Database IDs (Channel-as-Database architecture)
    CATALOG_CHANNEL_ID: int = Field(
        ..., 
        description="Channel for product catalog (pinned JSON message)"
    )
    DATABASE_CHANNEL_ID: int = Field(
        ..., 
        description="Channel for orders, users, and persistent data"
    )
    ADMIN_GROUP_ID: int = Field(
        ..., 
        description="Admin group for forwarding receipts and order management"
    )
    
    # Shop Settings
    SHOP_NAME: str = Field(default="Digital Shop", description="Shop display name")
    CURRENCY: str = Field(default="IRT", description="Currency symbol")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
