import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=os.getenv("GROQ_API_KEY")
)


def get_price_recommendation(title, current_price, inventory, max_price, ai_prompt=""):
    prompt = f"""You are a dynamic pricing assistant for an e-commerce store.

Product: {title}
Current price: ${current_price}
Current inventory: {inventory} units
Maximum allowed price: ${max_price}
Merchant instructions: {ai_prompt or "None provided"}

This product has been flagged for review because its inventory is at or below the
merchant's configured threshold. Assess how urgent the scarcity actually is based on
the real inventory number above (for example, 0 units is far more urgent than 20 or 40
units), and recommend a new price that reflects that urgency. The new price must be
higher than the current price but must not exceed the maximum allowed price. Write a
short, specific reason that references the actual inventory level, not a generic phrase.

Respond with ONLY valid JSON in this exact format, nothing else:
{{"recommended_price": <number>, "reason": "<short, specific explanation>"}}
"""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        text = response.choices[0].message.content.strip()

        # strip markdown code fences if present
        if text.startswith("```"):
            text = text.strip("`")
            text = text.replace("json", "", 1).strip()

        data = json.loads(text)

        if "recommended_price" not in data or "reason" not in data:
            return None

        return {
            "recommended_price": float(data["recommended_price"]),
            "reason": str(data["reason"])
        }

    except Exception as e:
        print("Gemini/Groq response error (ignored safely):", e)
        return None