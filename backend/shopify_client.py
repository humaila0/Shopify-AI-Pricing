import httpx
import os
from dotenv import load_dotenv

load_dotenv()

STORE = os.getenv("SHOPIFY_STORE")
TOKEN = os.getenv("SHOPIFY_ACCESS_TOKEN")
API_VERSION = "2024-10"
URL = f"https://{STORE}/admin/api/{API_VERSION}/graphql.json"

HEADERS = {
    "X-Shopify-Access-Token": TOKEN,
    "Content-Type": "application/json"
}


def fetch_products():
    query = """
    {
      products(first: 50) {
        edges {
          node {
            id
            title
            vendor
            productType
            variants(first: 1) {
              edges {
                node {
                  id
                  price
                  inventoryQuantity
                }
              }
            }
          }
        }
      }
    }
    """
    response = httpx.post(URL, headers=HEADERS, json={"query": query}, timeout=30)
    data = response.json()

    if "errors" in data:
        print("Shopify API error:", data["errors"])
        return []

    products = []
    for edge in data["data"]["products"]["edges"]:
        node = edge["node"]
        variant = node["variants"]["edges"][0]["node"] if node["variants"]["edges"] else None
        if variant:
            products.append({
                "product_id": node["id"],
                "variant_id": variant["id"],
                "title": node["title"],
                "vendor": node["vendor"],
                "product_type": node["productType"],
                "price": float(variant["price"]),
                "inventory": variant["inventoryQuantity"],
            })
    return products

def update_price(product_id: str, variant_id: str, new_price: float):
    mutation = """
    mutation productVariantsBulkUpdate($productId: ID!, $variants: [ProductVariantsBulkInput!]!) {
      productVariantsBulkUpdate(productId: $productId, variants: $variants) {
        productVariants {
          id
          price
        }
        userErrors {
          field
          message
        }
      }
    }
    """
    variables = {
        "productId": product_id,
        "variants": [
            {"id": variant_id, "price": str(new_price)}
        ]
    }
    response = httpx.post(URL, headers=HEADERS, json={"query": mutation, "variables": variables}, timeout=30)
    data = response.json()

    if "errors" in data:
        print("Shopify API error:", data["errors"])
        return False

    errors = data["data"]["productVariantsBulkUpdate"]["userErrors"]
    if errors:
        print("Update errors:", errors)
        return False

    return True