import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
DATABASE_PATH = Path(__file__).resolve().parent / "services.db"
app = FastAPI(title="AgentGuard Order Service")
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection
def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                customer_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        connection.commit()
class OrderRequest(BaseModel):
    idempotency_key: str
    customer_id: int
    product_id: int
    quantity: int
@app.on_event("startup")
def startup():
    initialize_database()
@app.post("/orders")
def create_order(request: OrderRequest):
    if request.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero."
        )
    with get_connection() as connection:
        existing = connection.execute(
            """
            SELECT * FROM orders
            WHERE idempotency_key = ?
            """,
            (request.idempotency_key,)
        ).fetchone()
        if existing:
            same = (
                existing["customer_id"] == request.customer_id
                and existing["product_id"] == request.product_id
                and existing["quantity"] == request.quantity
            )
            if not same:
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency key reused with different parameters."
                )
            return {
                "created": False,
                "order": dict(existing)
            }
        order_id = str(uuid.uuid4())
        connection.execute(
            """
            INSERT INTO orders (
                order_id,
                idempotency_key,
                customer_id,
                product_id,
                quantity,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                request.idempotency_key,
                request.customer_id,
                request.product_id,
                request.quantity,
                "created",
                datetime.now(timezone.utc).isoformat()
            )
        )
        connection.commit()
        order = connection.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,)
        ).fetchone()
    return {
        "created": True,
        "order": dict(order)
    }
@app.post("/orders/{order_id}/cancel")
def cancel_order(order_id: str):
    """Compensation action. Naturally idempotent."""
    with get_connection() as connection:
        order = connection.execute(
            "SELECT * FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
        if not order:
            raise HTTPException(status_code=404, detail="Order not found.")
        connection.execute(
            "UPDATE orders SET status = 'cancelled' WHERE order_id = ?",
            (order_id,)
        )
        connection.commit()
        order = connection.execute(
            "SELECT * FROM orders WHERE order_id = ?", (order_id,)
        ).fetchone()
    return {"cancelled": True, "order": dict(order)}


@app.get("/orders/by-key/{idempotency_key}")
def get_order_by_key(idempotency_key: str):
    with get_connection() as connection:
        order = connection.execute(
            """
            SELECT * FROM orders
            WHERE idempotency_key = ?
            """,
            (idempotency_key,)
        ).fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return dict(order)
