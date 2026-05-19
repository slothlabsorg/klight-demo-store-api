import os
import logging
import httpx

logger = logging.getLogger(__name__)

INVENTORY_API_URL = os.getenv("INVENTORY_API_URL", "http://inventory-api:8081")


async def get_stock(product_id: int) -> int:
    """Call inventory-api to get current stock for a product. Returns -1 on error."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{INVENTORY_API_URL}/stock/{product_id}")
            if resp.status_code == 200:
                return resp.json().get("quantity", 0)
    except Exception as e:
        logger.warning("Could not fetch stock for product %s: %s", product_id, e)
    return -1
