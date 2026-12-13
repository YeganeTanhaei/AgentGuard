import sqlite3
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


DATABASE_PATH = Path(__file__).resolve().parent / "inventory.db"

app = FastAPI(title="AgentGuard Inventory Service")


def get_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id INTEGER PRIMARY KEY,
                quantity INTEGER NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS reservations (
                reservation_id TEXT PRIMARY KEY,
                idempotency_key TEXT NOT NULL UNIQUE,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                created_at TEXT NOT NULL,
                order_id TEXT,
                status TEXT NOT NULL DEFAULT 'active'
            )
        """)

        # migration for databases created before order_id/status existed
        columns = {
            row["name"] for row in
            connection.execute("PRAGMA table_info(reservations)").fetchall()
        }
        if "order_id" not in columns:
            connection.execute(
                "ALTER TABLE reservations ADD COLUMN order_id TEXT"
            )
        if "status" not in columns:
            connection.execute(
                "ALTER TABLE reservations "
                "ADD COLUMN status TEXT NOT NULL DEFAULT 'active'"
            )

        connection.execute("""
            INSERT OR IGNORE INTO inventory (product_id, quantity)
            VALUES (501, 10)
        """)


class ReservationRequest(BaseModel):
    idempotency_key: str
    product_id: int
    quantity: int
    order_id: Optional[str] = None


class ReleaseRequest(BaseModel):
    reservation_id: str


@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/inventory/{product_id}")
def get_inventory(product_id: int):
    with get_connection() as connection:
        item = connection.execute(
            "SELECT * FROM inventory WHERE product_id = ?",
            (product_id,)
        ).fetchone()

    if not item:
        raise HTTPException(status_code=404, detail="Product not found.")

    return dict(item)


@app.post("/inventory/reserve")
def reserve_inventory(request: ReservationRequest):
    if request.quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero."
        )

    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")

        existing = connection.execute(
            """
            SELECT * FROM reservations
            WHERE idempotency_key = ?
            """,
            (request.idempotency_key,)
        ).fetchone()

        if existing:
            connection.commit()
            if (existing["product_id"] != request.product_id
                    or existing["quantity"] != request.quantity
                    or existing["order_id"] != request.order_id):
                raise HTTPException(
                    status_code=409,
                    detail="Idempotency key reused with different parameters."
                )
            return {
                "created": False,
                "reservation": dict(existing)
            }

        item = connection.execute(
            "SELECT * FROM inventory WHERE product_id = ?",
            (request.product_id,)
        ).fetchone()

        if not item:
            connection.rollback()
            raise HTTPException(
                status_code=404,
                detail="Product not found."
            )

        if item["quantity"] < request.quantity:
            connection.rollback()
            raise HTTPException(
                status_code=409,
                detail="Insufficient inventory."
            )

        connection.execute(
            """
            UPDATE inventory
            SET quantity = quantity - ?
            WHERE product_id = ?
            """,
            (request.quantity, request.product_id)
        )

        reservation_id = str(uuid.uuid4())

        connection.execute(
            """
            INSERT INTO reservations (
                reservation_id,
                idempotency_key,
                product_id,
                quantity,
                created_at,
                order_id
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                reservation_id,
                request.idempotency_key,
                request.product_id,
                request.quantity,
                datetime.now(timezone.utc).isoformat(),
                request.order_id
            )
        )

        reservation = connection.execute(
            """
            SELECT * FROM reservations
            WHERE reservation_id = ?
            """,
            (reservation_id,)
        ).fetchone()

        connection.commit()

    return {
        "created": True,
        "reservation": dict(reservation)
    }
@app.post("/inventory/release")
def release_inventory(request: ReleaseRequest):
    """Compensation action. Naturally idempotent."""
    with get_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        reservation = connection.execute(
            "SELECT * FROM reservations WHERE reservation_id = ?",
            (request.reservation_id,)
        ).fetchone()
        if not reservation:
            connection.rollback()
            raise HTTPException(
                status_code=404, detail="Reservation not found."
            )
        if reservation["status"] == "active":
            connection.execute(
                "UPDATE inventory SET quantity = quantity + ? "
                "WHERE product_id = ?",
                (reservation["quantity"], reservation["product_id"])
            )
            connection.execute(
                "UPDATE reservations SET status = 'released' "
                "WHERE reservation_id = ?",
                (request.reservation_id,)
            )
        reservation = connection.execute(
            "SELECT * FROM reservations WHERE reservation_id = ?",
            (request.reservation_id,)
        ).fetchone()
        connection.commit()
    return {"released": True, "reservation": dict(reservation)}


@app.get("/reservations/by-key/{idempotency_key}")
def get_reservation_by_key(idempotency_key: str):
    with get_connection() as connection:
        reservation = connection.execute(
            """
            SELECT * FROM reservations
            WHERE idempotency_key = ?
            """,
            (idempotency_key,)
        ).fetchone()

    if not reservation:
        raise HTTPException(
            status_code=404,
            detail="Reservation not found."
        )

    return {
        "found": True,
        "reservation": dict(reservation)
    }
