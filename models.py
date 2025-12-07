from typing import List, Optional
from pydantic import BaseModel

class Recipient(BaseModel):
    name: str
    age: int
    relation: str
    interests: List[str]
    budget: float
    additional_details: Optional[str] = None

class GiftIdea(BaseModel):
    search_term: str
    reasoning: str
    estimated_price: float
    thought_process: str = "Thinking..."
    elevator_pitch: str = "This is a great gift!"
    url: Optional[str] = None
    image_url: Optional[str] = None

class Product(BaseModel):
    title: str
    price: float
    url: str
    rating: Optional[str] = "N/A"
