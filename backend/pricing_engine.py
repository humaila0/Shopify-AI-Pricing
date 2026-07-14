from datetime import datetime
from database import SessionLocal, Settings, PriceHistory
from shopify_client import fetch_products, update_price
from groq_client import get_price_recommendation


def get_settings(db):
    settings = db.query(Settings).first()
    if not settings:
        # create default settings if none exist yet
        settings = Settings(threshold=50, max_price_percent=50.0, review_frequency="daily", ai_prompt="")
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def run_pricing_cycle():
    db = SessionLocal()
    settings = get_settings(db)

    products = fetch_products()
    results = []

    for product in products:
        inventory = product["inventory"]
        current_price = product["price"]

        # Rule 3: only process products at or below threshold
        if inventory > settings.threshold:
            continue

        max_price = round(current_price * (1 + settings.max_price_percent / 100), 2)

        ai_result = get_price_recommendation(
            title=product["title"],
            current_price=current_price,
            inventory=inventory,
            max_price=max_price,
            ai_prompt=settings.ai_prompt
        )

        # Rule 4: malformed/invalid AI responses ignored safely
        if ai_result is None:
            print(f"Skipped '{product['title']}' — invalid AI response")
            continue

        recommended_price = ai_result["recommended_price"]
        reason = ai_result["reason"]

        # Rule 1: must not exceed max allowed price
        if recommended_price > max_price:
            print(f"Skipped '{product['title']}' — exceeds max price")
            continue

        # Rule 2: must not be lower than current price
        if recommended_price < current_price:
            print(f"Skipped '{product['title']}' — below current price")
            continue

        # Apply price update in Shopify
        success = update_price(product["product_id"], product["variant_id"], recommended_price)
        if success:
            history = PriceHistory(
                product_id=product["product_id"],
                variant_id=product["variant_id"],
                product_title=product["title"],
                old_price=current_price,
                new_price=recommended_price,
                inventory=inventory,
                ai_reason=reason,
                timestamp=datetime.utcnow()
            )
            db.add(history)
            db.commit()

            results.append({
                "title": product["title"],
                "old_price": current_price,
                "new_price": recommended_price,
                "inventory": inventory,
                "reason": reason
            })
            print(f"Updated '{product['title']}': ${current_price} → ${recommended_price}")

    db.close()
    return results