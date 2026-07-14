from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from database import init_db, SessionLocal, Settings, PriceHistory
from shopify_client import fetch_products
from pricing_engine import run_pricing_cycle, get_settings
from scheduler import start_scheduler, reschedule
app = FastAPI(title="Shopify AI Dynamic Pricing Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
start_scheduler()

class SettingsUpdate(BaseModel):
    threshold: int
    max_price_percent: float
    review_frequency: str
    ai_prompt: Optional[str] = ""


@app.get("/")
def health():
    return {"status": "running"}


@app.get("/api/settings")
def get_settings_route():
    db = SessionLocal()
    settings = get_settings(db)
    result = {
        "threshold": settings.threshold,
        "max_price_percent": settings.max_price_percent,
        "review_frequency": settings.review_frequency,
        "ai_prompt": settings.ai_prompt,
    }
    db.close()
    return result


@app.post("/api/settings")
def update_settings(payload: SettingsUpdate):
    db = SessionLocal()
    settings = get_settings(db)
    settings.threshold = payload.threshold
    settings.max_price_percent = payload.max_price_percent
    old_frequency = settings.review_frequency
    settings.review_frequency = payload.review_frequency
    settings.ai_prompt = payload.ai_prompt
    db.commit()
    db.close()

    if payload.review_frequency != old_frequency:
        reschedule(payload.review_frequency)

    return {"status": "updated"}


@app.get("/api/products")
def get_products():
    return fetch_products()


@app.get("/api/price-history")
def get_price_history():
    db = SessionLocal()
    history = db.query(PriceHistory).order_by(PriceHistory.timestamp.desc()).all()
    result = [
        {
            "product_title": h.product_title,
            "old_price": h.old_price,
            "new_price": h.new_price,
            "inventory": h.inventory,
            "ai_reason": h.ai_reason,
            "timestamp": h.timestamp.isoformat(),
        }
        for h in history
    ]
    db.close()
    return result


@app.post("/api/pricing/run-now")
def run_now():
    results = run_pricing_cycle()
    return {"updated_count": len(results), "updates": results}