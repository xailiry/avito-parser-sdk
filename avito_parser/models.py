from dataclasses import dataclass, field
from typing import Optional

@dataclass
class AvitoItem:
    id: str
    title: str
    price: int
    url: str
    location: str
    image: Optional[str] = None
    description: str = ""
    params: dict = field(default_factory=dict)
    seller_name: Optional[str] = None
    seller_rating: Optional[float] = None
    seller_reviews: Optional[int] = None
    detail_fetched: bool = False

    @property
    def full_url(self) -> str:
        if self.url.startswith("http"):
            return self.url
        return f"https://www.avito.ru{self.url}"
