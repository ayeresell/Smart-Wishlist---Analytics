import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from config import Config
from handlers import router
from database import get_analytics_data

# Initialize Bot and Dispatcher
if Config.BOT_TOKEN:
    # Configure custom session if a custom server is provided (e.g. Local Bot API)
    session = None
    if Config.TELEGRAM_API_SERVER and "api.telegram.org" not in Config.TELEGRAM_API_SERVER:
        print(f"Using Custom Bot API Server: {Config.TELEGRAM_API_SERVER}")
        session = AiohttpSession(
            api=TelegramAPIServer.from_base(Config.TELEGRAM_API_SERVER)
        )

    bot = Bot(
        token=Config.BOT_TOKEN, 
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        session=session
    )
    dp = Dispatcher()
    dp.include_router(router)
else:
    bot = None
    dp = None
    print("Error: BOT_TOKEN is not set in environment variables.")

@asynccontextmanager
async def lifespan(app: FastAPI):
    if not bot:
        yield
        return

    # Startup: Set Webhook
    # We always set webhook as per user request, even with Local Bot API
    if Config.WEBHOOK_URL:
        webhook_endpoint = f"{Config.WEBHOOK_URL}/webhook"
        print(f"Setting webhook to: {webhook_endpoint}")
        
        # When using Local Bot API in Docker, the 'url' should be accessible by the API server.
        # If running on real server, this is the public domain.
        await bot.set_webhook(
            url=webhook_endpoint,
            secret_token=Config.WEBHOOK_SECRET
        )
    else:
        print("Warning: WEBHOOK_URL is not set. Bot might not receive updates.")
            
    yield
    
    # Shutdown: Remove Webhook and close session
    print("Removing webhook...")
    await bot.delete_webhook()
    await bot.session.close()

app = FastAPI(title="Smart Wishlist & Analytics", lifespan=lifespan)

@app.post("/webhook")
async def telegram_webhook(request: Request):
    """
    Endpoint to receive updates from Telegram.
    """
    if not bot or not dp:
        raise HTTPException(status_code=500, detail="Bot is not configured")

    # Security check
    if Config.WEBHOOK_SECRET:
        secret_header = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if secret_header != Config.WEBHOOK_SECRET:
            raise HTTPException(status_code=403, detail="Invalid secret token")

    try:
        data = await request.json()
        update = types.Update.model_validate(data, context={"bot": bot})
        await dp.feed_update(bot, update)
    except Exception as e:
        print(f"Error processing update: {e}")
        return {"status": "error", "message": str(e)}

    return {"status": "ok"}

@app.get("/analytics")
async def get_analytics():
    """
    Returns JSON report:
    {
       "total_leads": int,
       "vip_leads_count": int,
       "average_price": float
    }
    """
    leads = await get_analytics_data()
    
    if not leads:
        return {
            "total_leads": 0,
            "vip_leads_count": 0,
            "average_price": 0.0
        }
        
    total_leads = len(leads)
    vip_leads = sum(1 for lead in leads if lead.get('status') == 'vip_lead')
    
    # Calculate average price safely
    total_price = sum(float(lead.get('price', 0)) for lead in leads)
    average_price = round(total_price / total_leads, 2)
    
    return {
        "total_leads": total_leads,
        "vip_leads_count": vip_leads,
        "average_price": average_price
    }
