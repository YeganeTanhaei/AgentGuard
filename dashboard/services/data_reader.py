import sqlite3
from pathlib import Path
import pandas as pd
import httpx

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in __import__("sys").path:
    __import__("sys").path.insert(0, str(ROOT))

from database.database import current_path

DB = {
    "agentguard": current_path(),
    "orders": ROOT / "services/services.db",
    "inventory": ROOT / "services/inventory.db",
    "payments": ROOT / "services/payment.db",
}

URLS = {
    "Order": "http://127.0.0.1:8001/docs",
    "Inventory": "http://127.0.0.1:8002/docs",
    "Payment": "http://127.0.0.1:8003/docs",
}


def read(db, query):
    """Empty frame (not a crash) when a database/table does not exist yet."""
    path = Path(DB[db])
    if not path.exists():
        return pd.DataFrame()
    try:
        with sqlite3.connect(path) as conn:
            return pd.read_sql_query(query, conn)
    except (sqlite3.Error, pd.errors.DatabaseError):
        return pd.DataFrame()


def services():
    result = {}
    for name, url in URLS.items():
        try:
            result[name] = httpx.get(url, timeout=2).status_code == 200
        except httpx.RequestError:
            result[name] = False
    return result


def operations():
    return read(
        "agentguard",
        """
        SELECT operation_id, workflow_id, step_name, service_name,
               idempotency_key, status, request_data, result_data,
               error_message, created_at, updated_at
        FROM operations
        WHERE workflow_id NOT LIKE 'test-%'
        ORDER BY updated_at DESC
        """
    )


def checkpoints():
    return read(
        "agentguard",
        """
        SELECT checkpoint_id, workflow_id, step_name, status, created_at
        FROM checkpoints
        WHERE workflow_id NOT LIKE 'test-%'
        ORDER BY checkpoint_id DESC
        """
    )


def workflows():
    return read(
        "agentguard",
        """
        SELECT workflow_id, COUNT(*) AS operations,
               SUM(status='completed') AS completed,
               SUM(status='failed') AS failed,
               SUM(status='unknown') AS unknown
        FROM operations
        WHERE workflow_id NOT LIKE 'test-%'
        GROUP BY workflow_id
        """
    )


def orders():
    return read(
        "orders",
        "SELECT order_id, idempotency_key, customer_id, product_id, quantity, status, created_at FROM orders"
    )


def inventory():
    return read("inventory", "SELECT product_id, quantity FROM inventory")


def reservations():
    return read(
        "inventory",
        "SELECT reservation_id, idempotency_key, product_id, quantity, created_at FROM reservations"
    )


def payments():
    return read(
        "payments",
        "SELECT payment_id, idempotency_key, order_id, amount, status, created_at FROM payments"
    )
