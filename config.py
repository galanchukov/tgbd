import os
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()


class Config(BaseModel):
    bot_token: str = os.getenv("BOT_TOKEN")
    firebase_credentials_path: str = os.getenv("FIREBASE_CREDENTIALS_PATH")
    admin_chat_id: int = int(os.getenv("ADMIN_CHAT_ID"))
    timezone: str = os.getenv("SERVER_TIMEZONE", "UTC")

    class Config:
        # Allow extra fields for flexibility
        extra = "allow"

config = Config()