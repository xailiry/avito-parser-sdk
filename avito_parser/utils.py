import re

DESKTOP_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"

# Basic city slugs mapping
CITY_SLUGS = {
    "москва": "moskva",
    "санкт-петербург": "sankt-peterburg",
    "екатеринбург": "ekaterinburg",
    "новосибирск": "novosibirsk",
    "казань": "kazan",
    "россия": "rossiya",
}

def resolve_city_slug(city: str) -> str:
    return CITY_SLUGS.get(city.lower().strip(), "rossiya")

def parse_price_text(text: str) -> int:
    if not text:
        return 0
    digits = re.sub(r"\D", "", text)
    return int(digits) if digits else 0
