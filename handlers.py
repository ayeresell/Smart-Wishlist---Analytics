from aiogram import Router, F, types
from aiogram.filters import CommandStart
from database import upsert_user, create_lead
from services import parse_url, ParsingError

router = Router()

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    user = message.from_user
    # Ensure username is available, otherwise use first name or placeholder
    username = user.username if user.username else user.first_name
    
    await upsert_user(user.id, username)
    await message.answer(
        f"Привет, {user.first_name}! 👋\n"
        "Отправь мне ссылку на товар, и я сохраню его в твой умный вишлист."
    )

@router.message(F.text.startswith("http"))
async def process_link(message: types.Message):
    url = message.text.strip()
    # Notify user that processing has started
    status_msg = await message.answer("🔍 Обрабатываю ссылку...")

    try:
        # Parse the URL
        data = await parse_url(url)
        
        # CRM Logic
        status = "vip_lead" if data.price > 50000 else "regular"
        
        # Save to Database
        lead_data = {
            "user_id": message.from_user.id,
            "url": url,
            "title": data.title,
            "price": data.price,
            "status": status
        }
        await create_lead(lead_data)
        
        # Send Success Response
        await status_msg.edit_text(
            f"✅ <b>Сохранено:</b> {data.title}\n"
            f"💰 <b>Цена:</b> {data.price}\n"
            f"🏷 <b>Статус:</b> {status}",
            parse_mode="HTML"
        )
        
    except ParsingError as e:
        await status_msg.edit_text(f"❌ Не удалось прочитать ссылку.\nПричина: {str(e)}")
    except Exception as e:
        await status_msg.edit_text(f"❌ Внутренняя ошибка сервера: {str(e)}")

@router.message()
async def unknown_message(message: types.Message):
    await message.answer("Пожалуйста, отправь валидную ссылку, которая начинается с 'http' или 'https'.")
