import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
DATABASE_PATH = Path(__file__).resolve().parent / "payment.db"
app = FastAPI(title="AgentGuard Payment Service")
def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection
def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                payment_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                order_id TEXT NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        connection.commit()
class PaymentRequest(BaseModel):
    idempotency_key: str
    order_id: str
    amount: float
@app.on_event("startup")
def startup():
    initialize_database()
@app.post("/payments")
def create_payment(request: PaymentRequest):
    if request.amount <= 0:
        raise HTTPException(
            status_code=400,
            detail="Amount must be greater than zero."
        )
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        existing = connection.execute(
            """
            SELECT * FROM payments
            WHERE idempotency_key = ?
            """,
            (request.idempotency_key,)
        ).fetchone()
        if existing:
            connection.commit()
            if (existing["order_id"] != request.order_id
                    or float(existing["amount"]) != float(request.amount)):
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency key reused with different parameters."
                )
            return {
                "created": False,
                "payment": dict(existing)
            }
        payment_id = str(uuid.uuid4())
        connection.execute(
            """
            INSERT INTO payments (
                payment_id,
                idempotency_key,
                order_id,
                amount,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payment_id,
                request.idempotency_key,
                request.order_id,
                request.amount,
                "completed",
                datetime.now(timezone.utc).isoformat()
            )
        )
        payment = connection.execute(
            """
            SELECT * FROM payments
            WHERE payment_id = ?
            """,
            (payment_id,)
        ).fetchone()
        connection.commit()
    return {
        "created": True,
        "payment": dict(payment)
    }
@app.get("/payments/by-key/{idempotency_key}")
def get_payment_by_key(idempotency_key: str):
    with get_connection() as connection:
        payment = connection.execute(
            """
            SELECT * FROM payments
            WHERE idempotency_key = ?
            """,
            (idempotency_key,)
        ).fetchone()
    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment not found."
        )
    return dict(payment)
