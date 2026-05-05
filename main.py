import asyncio
import logging
from avito_parser import AvitoParser, resolve_city_slug

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

async def main():
    # Initialize parser (headless=False if you want to see the browser)
    parser = AvitoParser(headless=True)
    
    try:
        query = "iphone 15"
        city = resolve_city_slug("москва")
        
        print(f"Searching for '{query}' in {city}...")
        items = await parser.search(query, city)
        
        if not items:
            print("No items found.")
            return

        # Take first 3 items and fetch details
        for it in items[:3]:
            print(f"\n--- Found: {it.title} ---")
            print(f"Price: {it.price} RUB")
            print(f"URL: {it.full_url}")
            
            print(f"Fetching details for {it.id}...")
            await parser.fetch_details(it)
            
            print(f"Seller: {it.seller_name} ({it.seller_rating} stars, {it.seller_reviews} reviews)")
            print(f"Description length: {len(it.description)} characters")
            if it.params:
                print(f"Params: {it.params}")

    finally:
        await parser.stop()

if __name__ == "__main__":
    asyncio.run(main())
