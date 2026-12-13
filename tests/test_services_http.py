"""HTTP service semantics (in-process via TestClient, temp databases)."""
import importlib

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def clients(tmp_path, monkeypatch):
    out = {}
    for name in ("order", "inventory", "payment"):
        mod = importlib.import_module(f"services.{name}_service")
        monkeypatch.setattr(mod, "DATABASE_PATH", tmp_path / f"{name}.db")
        out[name] = TestClient(mod.app)
        out[name].__enter__()                    # runs startup (creates tables)
    yield out
    for c in out.values():
        c.__exit__(None, None, None)


def test_order_key_replay_and_conflict(clients):
    body = {"idempotency_key": "k", "customer_id": 1, "product_id": 501,
            "quantity": 2}
    a = clients["order"].post("/orders", json=body).json()
    b = clients["order"].post("/orders", json=body).json()
    assert a["created"] and not b["created"]
    assert a["order"]["order_id"] == b["order"]["order_id"]
    c = clients["order"].post("/orders", json={**body, "quantity": 3})
    assert c.status_code == 409


def test_payment_key_conflict(clients):
    body = {"idempotency_key": "k", "order_id": "o1", "amount": 100.0}
    assert clients["payment"].post("/payments", json=body).status_code == 200
    assert clients["payment"].post("/payments", json=body).status_code == 200
    r = clients["payment"].post("/payments", json={**body, "amount": 999.0})
    assert r.status_code == 409


def test_inventory_order_dependency_and_conflict(clients):
    inv = clients["inventory"]
    body = {"idempotency_key": "k", "order_id": "o1", "product_id": 501,
            "quantity": 2}
    first = inv.post("/inventory/reserve", json=body).json()
    assert first["reservation"]["order_id"] == "o1"
    assert inv.post("/inventory/reserve", json=body).json()["created"] is False
    assert inv.post("/inventory/reserve",
                    json={**body, "order_id": "o2"}).status_code == 409


def test_release_restores_stock_once(clients):
    inv = clients["inventory"]
    r = inv.post("/inventory/reserve", json={
        "idempotency_key": "k", "order_id": "o1", "product_id": 501,
        "quantity": 4}).json()["reservation"]
    assert inv.get("/inventory/501").json()["quantity"] == 6
    for _ in range(2):                                # idempotent compensation
        assert inv.post("/inventory/release",
                        json={"reservation_id": r["reservation_id"]}
                        ).status_code == 200
    assert inv.get("/inventory/501").json()["quantity"] == 10


def test_cancel_order_is_idempotent(clients):
    o = clients["order"].post("/orders", json={
        "idempotency_key": "k", "customer_id": 1, "product_id": 501,
        "quantity": 1}).json()["order"]
    for _ in range(2):
        r = clients["order"].post(f"/orders/{o['order_id']}/cancel")
        assert r.status_code == 200 and r.json()["order"]["status"] == "cancelled"
    assert clients["order"].post("/orders/nope/cancel").status_code == 404


def test_concurrent_reservations_never_oversell(clients):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    inv = clients["inventory"]
    barrier = Barrier(2)

    def reserve(key):
        barrier.wait()
        return inv.post("/inventory/reserve", json={
            "idempotency_key": key,
            "order_id": key,
            "product_id": 501,
            "quantity": 7,
        })

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(reserve, "concurrent-a"),
            pool.submit(reserve, "concurrent-b"),
        ]
        responses = [f.result() for f in futures]

    assert sorted(r.status_code for r in responses) == [200, 409]

    assert inv.get("/inventory/501").json()["quantity"] == 3

    import importlib
    import sqlite3
    service = importlib.import_module("services.inventory_service")
    with sqlite3.connect(service.DATABASE_PATH) as db:
        count = db.execute(
            "SELECT COUNT(*) FROM reservations"
        ).fetchone()[0]
    assert count == 1
