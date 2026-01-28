import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")
    BOT_TOKEN = os.getenv("BOT_TOKEN")
    
    # Telegram Bot API Server Configuration
    TELEGRAM_API_ID = os.getenv("TELEGRAM_API_ID")
    TELEGRAM_API_HASH = os.getenv("TELEGRAM_API_HASH")
    TELEGRAM_API_SERVER = os.getenv("TELEGRAM_API_SERVER", "https://api.telegram.org")
    
    # Run Mode: 'webhook' or 'polling'
    RUN_MODE = os.getenv("RUN_MODE", "webhook")

    # Webhook Settings
    WEBHOOK_URL = os.getenv("WEBHOOK_URL")
    WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "my-secret-token")

# Validation
if not all([Config.SUPABASE_URL, Config.SUPABASE_KEY, Config.BOT_TOKEN]):
    print("Warning: Missing some environment variables (SUPABASE_URL, SUPABASE_KEY, BOT_TOKEN).")
