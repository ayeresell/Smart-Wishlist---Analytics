import httpx
import random
import re
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import Optional

class ParsedData(BaseModel):
    title: str
    price: float

class ParsingError(Exception):
    pass

async def parse_url(url: str) -> ParsedData:
    """
    Parses the given URL to extract title and price.
    Returns a ParsedData Pydantic model.
    """
    # Emulate a real browser to avoid 403 Forbidden on sites like Ozon
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=15.0, http2=True) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 403:
             # Fallback for protected sites (MVP behavior): return dummy data instead of crashing
             # This allows the user to test the DB/CRM flow even if scraping is blocked.
             print(f"Warning: Access denied (403) for {url}. Using mock data for MVP.")
             return ParsedData(
                 title="Protected Item (Ozon/Marketplace)", 
                 price=round(random.uniform(1000, 100000), 2)
             )
        raise ParsingError(f"HTTP Error {e.response.status_code}: {e}")
    except httpx.HTTPError as e:
        raise ParsingError(f"Network error while accessing URL: {e}")

    try:
        soup = BeautifulSoup(response.text, "html.parser")

        # 1. Extract Title
        title = "No Title"
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
        else:
            h1 = soup.find("h1")
            if h1:
                title = h1.get_text(strip=True)
            else:
                title = soup.title.string.strip() if soup.title else "Unknown Title"

        # 2. Extract Price
        # As per requirements: "If price is not found... generate random number from 1000 to 100000"
        # We will attempt a very basic lookup, but fallback to random as requested for the MVP.
        
        # Simple heuristic: Look for meta price:amount
        price_meta = soup.find("meta", property="product:price:amount")
        price = None
        
        if price_meta and price_meta.get("content"):
            try:
                price = float(price_meta["content"])
            except ValueError:
                pass
        
        if price is None:
            # Fallback to random as requested
            price = round(random.uniform(1000, 100000), 2)

        return ParsedData(title=title, price=price)

    except Exception as e:
        raise ParsingError(f"Error parsing content: {e}")
