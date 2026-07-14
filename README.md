# Shopify AI Dynamic Pricing Assistant

## The problem this solves

Merchants running a Shopify store constantly face a manual, reactive pricing
problem: when a product's stock runs low, its price should usually go up to
reflect scarcity and slow down sell-out — but nobody has time to check
inventory levels across dozens or hundreds of products every day and manually
adjust prices one by one.

This app automates that decision. It runs on a schedule the merchant chooses
(hourly, daily, weekly, or monthly), checks every product's current stock
level against a threshold the merchant sets, and for anything running low, asks
an AI model to recommend a new, higher price — within hard limits the merchant
controls, so the AI can never overprice a product or accidentally lower one.
Every price change it makes is logged with a timestamp and a plain-English
reason, so the merchant always has a transparent record of what changed and why.

In short: **it turns "I should really check on my low-stock pricing" into
something that just happens automatically, safely, and visibly.**

## How it works, end to end

1. On a schedule (or on-demand via "Run pricing now"), the backend fetches the
   merchant's full product list live from Shopify — nothing is cached or
   hardcoded, so newly added products are picked up automatically on the next run.
2. Each product's inventory is checked against the merchant's **Inventory
   Threshold** setting. Products with healthy stock are skipped entirely.
3. For each low-stock product, the AI is given the current price, inventory
   count, a maximum allowed price (calculated from the merchant's **Max Price
   Increase %**), and any optional custom instructions the merchant wrote
   (e.g. "be aggressive for premium products").
4. The AI's response is validated in code before anything happens:
   - Rejected if it exceeds the maximum allowed price
   - Rejected if it's lower than the current price
   - Silently skipped if the AI's response isn't valid, parseable JSON
5. Only a response that survives all three checks gets written back to
   Shopify and logged to the price history table.
6. The React dashboard shows the merchant three views: current products,
   full price history with AI reasoning, and a settings page to control
   everything above.

## Tech stack

- **Backend:** Python, FastAPI, SQLAlchemy, SQLite, APScheduler
- **Frontend:** React (Vite), Shopify Polaris
- **AI:** Groq (Llama 3.3 70B) — see note below
- **Shopify:** Admin GraphQL API

### Note on AI provider

The task specification calls for Gemini. During development, Google AI
Studio requested billing verification despite Pakistan being listed as a
supported region for the Gemini API. To keep the project moving within the
timeline, I integrated **Groq** instead, which is fully free with no billing
requirement. The integration pattern is identical — both are called through
an OpenAI-compatible chat completion interface — so swapping back to Gemini
is a small, contained change limited to `groq_client.py` (renaming the base
URL, key, and model name).

## Project structure

```
shopify-ai-pricing/
├── backend/
│   ├── main.py              # FastAPI app and API routes
│   ├── database.py          # SQLAlchemy models (Settings, PriceHistory)
│   ├── shopify_client.py    # Shopify Admin GraphQL API integration
│   ├── groq_client.py       # AI pricing recommendation logic
│   ├── pricing_engine.py    # Core validation rules and orchestration
│   ├── scheduler.py         # Automatic scheduled runs (APScheduler)
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── App.jsx           # Dashboard: Products, Price History, Settings tabs
    │   └── main.jsx
    └── package.json
```

## Setup instructions

### Prerequisites

- Python 3.10+
- Node.js 18+
- A Shopify Partner account with a development store
- A Groq API key (free, no billing) from https://console.groq.com

### 1. Shopify setup

1. Create a Shopify Partner account and a development store.
2. In the store admin, go to **Settings → Apps and sales channels → Develop apps**.
3. Create a custom app and configure Admin API scopes:
   `read_products`, `write_products`, `read_inventory`, `write_inventory`.
4. Install the app and copy the **Admin API access token**.

### 2. Backend setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

pip install -r requirements.txt
```

Create a `.env` file in `backend/` (see `.env.example`):

```
SHOPIFY_STORE=your-store.myshopify.com
SHOPIFY_ACCESS_TOKEN=your_shopify_admin_api_token
GROQ_API_KEY=your_groq_api_key
```

Run the backend:

```bash
uvicorn main:app --reload
```

API docs available at `http://127.0.0.1:8000/docs`.

### 3. Frontend setup

```bash
cd frontend
npm install
npm run dev
```

Dashboard available at `http://localhost:5173`.

## Validation rules implemented

| Rule   | Description                                                               | Location            |
| ------ | ------------------------------------------------------------------------- | ------------------- |
| Rule 1 | Recommended price never exceeds the maximum allowed price                 | `pricing_engine.py` |
| Rule 2 | Recommended price is never lower than the current price                   | `pricing_engine.py` |
| Rule 3 | Only products at or below the inventory threshold are processed           | `pricing_engine.py` |
| Rule 4 | Malformed or invalid AI responses are safely ignored, never crash the run | `groq_client.py`    |

## Known limitations

- Settings are stored as a single global row (single-merchant demo scope,
  not multi-tenant).
- "Maximum Allowed Price" is implemented as a percentage increase over
  current price rather than a fixed dollar amount, to make the rule
  generalizable across products with very different price points.
- No manual approval flow, per the task specification — price changes are
  applied automatically.
