import os
import yaml
from typing import List, Dict, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from models import Recipient, GiftIdea
from advisor import OpenRouterAdvisor
from shopping_agent import ShoppingAgent
from search_service import search_amazon_product

load_dotenv()

app = FastAPI()

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Global Agents
advisor = OpenRouterAdvisor()
# We keep a global shopper instance to maintain the browser session
shopper = ShoppingAgent(headless=False)
shopper_started = False

from main import MODELS_TO_ASK

# --- Pydantic Models for API ---
class RecipientRequest(BaseModel):
    name: str
    age: int
    relation: str
    interests: List[str]
    budget: float
    additional_details: Optional[str] = None

class SuggestionResponse(BaseModel):
    model_name: str
    search_term: str
    reasoning: str
    estimated_price: float
    thought_process: str
    elevator_pitch: str
    url: Optional[str] = None
    image_url: Optional[str] = None

class CouncilResponse(BaseModel):
    suggestions: Dict[str, SuggestionResponse]

class JudgeRequest(BaseModel):
    recipient: RecipientRequest
    suggestions: Dict[str, SuggestionResponse]

class JudgeResponse(BaseModel):
    winner_model: str
    winner_idea: SuggestionResponse
    judge_reasoning: str

class SearchRequest(BaseModel):
    query: str

class ProductResponse(BaseModel):
    title: str
    price: float
    url: str
    rating: str

class BuyRequest(BaseModel):
    product_url: str

# --- Endpoints ---

@app.get("/api/recipients")
def get_recipients():
    with open("recipients.yaml", "r") as f:
        data = yaml.safe_load(f)
    return data["recipients"]

@app.get("/api/models")
def get_models():
    """Returns the list of available AI models for the council."""
    return list(MODELS_TO_ASK.keys())

@app.post("/api/council/ask_one")
def ask_single_model(recipient: RecipientRequest, model_name: str):
    """Asks a single specific model for a suggestion."""
    if model_name not in MODELS_TO_ASK:
        raise HTTPException(status_code=404, detail="Model not found")

    model_id = MODELS_TO_ASK[model_name]
    
    person = Recipient(
        name=recipient.name,
        age=recipient.age,
        relation=recipient.relation,
        interests=recipient.interests,
        budget=recipient.budget,
        additional_details=recipient.additional_details
    )

    idea = advisor.get_suggestion(model_id, person)
    
    # Enrich with Real Search Data
    print(f"[INFO] Searching for real URL for: {idea.search_term}")
    search_data = search_amazon_product(idea.search_term)
    
    final_url = search_data.get("url")
    final_image = search_data.get("image_url")
    
    # Ultimate Fallback: If no URL found, construct search URL
    if not final_url:
        final_url = f"https://www.amazon.com/s?k={idea.search_term.replace(' ', '+')}"
    
    return SuggestionResponse(
        model_name=model_name,
        search_term=idea.search_term,
        reasoning=idea.reasoning,
        estimated_price=idea.estimated_price,
        thought_process=idea.thought_process,
        elevator_pitch=idea.elevator_pitch,
        url=final_url,
        image_url=final_image
    )

@app.post("/api/council/deliberate")
def get_council_suggestions(recipient: RecipientRequest):
    person = Recipient(
        name=recipient.name,
        age=recipient.age,
        relation=recipient.relation,
        interests=recipient.interests,
        budget=recipient.budget,
        additional_details=recipient.additional_details
    )
    
    results = {}
    for friendly_name, model_id in MODELS_TO_ASK.items():
        idea = advisor.get_suggestion(model_id, person)
        results[friendly_name] = SuggestionResponse(
            model_name=friendly_name,
            search_term=idea.search_term,
            reasoning=idea.reasoning,
            estimated_price=idea.estimated_price,
            thought_process=idea.thought_process,
            elevator_pitch=idea.elevator_pitch,
            url=idea.url,
            image_url=idea.image_url
        )
    
    return {"suggestions": results}

@app.post("/api/council/judge")
def judge_suggestions(req: JudgeRequest):
    person = Recipient(
        name=req.recipient.name,
        age=req.recipient.age,
        relation=req.recipient.relation,
        interests=req.recipient.interests,
        budget=req.recipient.budget,
        additional_details=req.recipient.additional_details
    )
    
    # Convert back to GiftIdea objects for the advisor
    suggestions_map = {}
    for key, item in req.suggestions.items():
        suggestions_map[key] = GiftIdea(
            search_term=item.search_term,
            reasoning=item.reasoning,
            estimated_price=item.estimated_price
        )
        
    winner_key, judge_reasoning = advisor.select_best_gift(suggestions_map, person)
    
    # Handle failure/fallback
    if winner_key not in req.suggestions:
         winner_key = list(req.suggestions.keys())[0]

    return {
        "winner_model": winner_key,
        "winner_idea": req.suggestions[winner_key],
        "judge_reasoning": judge_reasoning
    }

@app.post("/api/shop/search")
def search_products(req: SearchRequest):
    global shopper_started
    if not shopper_started:
        shopper.start()
        shopper_started = True
        
    products = shopper.search_amazon(req.query)
    return [
        ProductResponse(
            title=p.title,
            price=p.price,
            url=p.url,
            rating=p.rating
        ) for p in products
    ]

@app.post("/api/shop/buy")
def buy_product(req: BuyRequest):
    global shopper_started
    if not shopper_started:
        shopper.start()
        shopper_started = True

    shopper.add_to_cart_and_checkout(req.product_url)
    return {"status": "action_required", "message": "Please complete purchase in browser window"}

@app.on_event("shutdown")
def shutdown_event():
    shopper.stop()
