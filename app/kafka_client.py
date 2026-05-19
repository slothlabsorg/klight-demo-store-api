import json
import os
import logging
from confluent_kafka import Producer

logger = logging.getLogger(__name__)

KAFKA_BOOTSTRAP = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
TOPIC = os.getenv("KAFKA_TOPIC_SALE_CREATED", "sale.created")

_producer: Producer | None = None


def get_producer() -> Producer:
    global _producer
    if _producer is None:
        _producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP})
    return _producer


def produce_sale_created(product_id: int, quantity: int) -> None:
    from datetime import datetime, timezone
    msg = {
        "product_id": product_id,
        "quantity": quantity,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    try:
        get_producer().produce(
            TOPIC,
            value=json.dumps(msg).encode("utf-8"),
            key=str(product_id).encode("utf-8"),
        )
        get_producer().flush(timeout=5)
        logger.info("Produced sale.created: %s", msg)
    except Exception as e:
        logger.error("Failed to produce sale.created: %s", e)
