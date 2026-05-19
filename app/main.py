import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.database import engine, get_db, ensure_db_exists
from app.models import Base, Product, Sale
from app.kafka_client import produce_sale_created
from app.inventory import get_stock

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_db_exists()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="store-api", lifespan=lifespan)


class SaleRequest(BaseModel):
    product_id: int
    quantity: int = 1


@app.get("/health")
def health():
    return {"status": "ok", "service": "store-api"}


@app.get("/products")
async def list_products(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    result = []
    for p in products:
        stock = await get_stock(p.id)
        result.append({
            "id": p.id,
            "name": p.name,
            "price": float(p.price),
            "description": p.description or "",
            "stock": stock,
        })
    return result


@app.post("/sales", status_code=201)
def create_sale(req: SaleRequest, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == req.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    sale = Sale(product_id=req.product_id, quantity=req.quantity)
    db.add(sale)
    db.commit()
    db.refresh(sale)

    produce_sale_created(req.product_id, req.quantity)

    return {"sale_id": sale.id, "product_id": sale.product_id, "quantity": sale.quantity}


@app.get("/sales")
def list_sales(db: Session = Depends(get_db)):
    return db.query(Sale).all()
