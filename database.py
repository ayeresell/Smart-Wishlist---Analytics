import asyncio
from supabase import create_client, Client
from config import Config

# Initialize Supabase client
# Note: The official supabase-py client is synchronous. 
# We will wrap calls in asyncio.to_thread to prevent blocking the FastAPI event loop.
if Config.SUPABASE_URL and Config.SUPABASE_KEY:
    supabase: Client = create_client(Config.SUPABASE_URL, Config.SUPABASE_KEY)
else:
    supabase = None

async def upsert_user(user_id: int, username: str):
    """
    Upserts a user into the 'users' table.
    """
    if not supabase: return
    
    data = {
        "id": user_id,
        "username": username
    }
    # Use upsert to handle both new and existing users
    await asyncio.to_thread(lambda: supabase.table("users").upsert(data).execute())

async def create_lead(lead_data: dict):
    """
    Inserts a new lead into the 'leads' table.
    """
    if not supabase: return
    
    await asyncio.to_thread(lambda: supabase.table("leads").insert(lead_data).execute())

async def get_analytics_data():
    """
    Fetches lead data for analytics calculation.
    Returns a list of dicts with 'price' and 'status'.
    """
    if not supabase: return []

    # Fetch only necessary fields to optimize
    response = await asyncio.to_thread(
        lambda: supabase.table("leads").select("price,status").execute()
    )
    return response.data
