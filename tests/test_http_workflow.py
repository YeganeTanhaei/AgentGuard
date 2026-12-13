"""The demo path (agent.workflow + HttpTransport) against the real FastAPI
services, in-process (no sockets)."""
import importlib

import httpx
import pytest
from fastapi.testclient import TestClient

from agent.workflow import run_workflow
from database.database import get_connection

PORTS = {8001: "order", 8002: "inventory", 8003: "payment"}


class Router(httpx.BaseTransport):
    """Sends each request to the in-process app that owns its port."""

    def __init__(self, clients, lose_first_response_of=None):
        self.clients = clients
        self.lose = lose_first_response_of   # e.g. ("POST", "/orders")
        self.lost = False
        self.calls = []

    def handle_request(self, request):
        client = self.clients[PORTS[request.url.port]]
        r = client.request(request.method, request.url.path,
                           content=request.content or None,
                           headers={"content-type": "application/json"})
        self.calls.append((request.method, request.url.path, r.status_code))
        if (not self.lost and self.lose
                and (request.method, request.url.path) == self.lose):
            self.lost = True
            raise httpx.ReadError("response lost", request=request)
        return httpx.Response(r.status_code, content=r.content,
                              headers={"content-type": "application/json"})


@pytest.fixture()
def clients(tmp_path, monkeypatch):
    out = {}
    for name in ("order", "inventory", "payment"):
        mod = importlib.import_module(f"services.{name}_service")
        monkeypatch.setattr(mod, "DATABASE_PATH", tmp_path / f"{name}.db")
        out[name] = TestClient(mod.app)
        out[name].__enter__()
    yield out
    for c in out.values():
        c.__exit__(None, None, None)


def _count(client, path):
    return client.get(path).json()


def test_happy_path_completes(clients):
    r = run_workflow(1, 501, 2, 100.0, workflow_id="h1",
                     transport=Router(clients))
    assert r["status"] == "completed"
    assert clients["inventory"].get("/inventory/501").json()["quantity"] == 8


def test_lost_response_then_resume_creates_exactly_one_order(clients):
    router = Router(clients, lose_first_response_of=("POST", "/orders"))
    with pytest.raises(RuntimeError):
        run_workflow(1, 501, 1, 100.0, workflow_id="lr", transport=router)
    r = run_workflow(1, 501, 1, 100.0, workflow_id="lr", transport=router)
    assert r["status"] == "completed"
    posts = [c for c in router.calls if c[:2] == ("POST", "/orders")]
    assert len(posts) == 1                     # verified instead of re-sent
    with get_connection() as db:
        statuses = {row[0]: row[1] for row in db.execute(
            "SELECT step_name, status FROM operations WHERE workflow_id='lr'")}
    assert statuses == {"create_order": "completed",
                        "reserve_inventory": "completed",
                        "create_payment": "completed"}


def test_insufficient_stock_aborts_and_compensates(clients):
    router = Router(clients)
    r = run_workflow(1, 501, 99, 100.0, workflow_id="ins",
                     transport=router)
    assert r["status"] == "aborted" and r["failed_step"] == "reserve_inventory"
    assert r["compensated"] == ["create_order"]
    with get_connection() as db:
        key = db.execute("SELECT idempotency_key FROM operations WHERE "
                         "workflow_id='ins' AND step_name='create_order'"
                         ).fetchone()[0]
    assert clients["order"].get(f"/orders/by-key/{key}").json()["status"] == "cancelled"
    assert clients["inventory"].get("/inventory/501").json()["quantity"] == 10
    assert not any(
        method == "POST" and path == "/payments"
        for method, path, status in router.calls
    )
    payment_service = importlib.import_module("services.payment_service")
    import sqlite3
    with sqlite3.connect(payment_service.DATABASE_PATH) as db:
        assert db.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 0


class FailReleaseRouter(Router):
    """Inject one failed inventory-release response."""

    def __init__(self, clients):
        super().__init__(clients)
        self.failed_release = False

    def handle_request(self, request):
        if (request.method == "POST"
                and request.url.path == "/inventory/release"
                and not self.failed_release):
            self.failed_release = True
            self.calls.append(("POST", "/inventory/release", 500))
            return httpx.Response(
                500,
                json={"detail": "Injected compensation failure"},
            )

        return super().handle_request(request)


def test_compensation_failure_is_recorded_as_pending(clients):
    router = FailReleaseRouter(clients)

    result = run_workflow(
        101, 501, 2, 0.0,
        workflow_id="comp-failure",
        transport=router,
        max_attempts=1,
    )

    assert result["status"] == "aborted"
    assert result["failed_step"] == "create_payment"
    assert result["compensated"] == ["create_order"]
    assert result["compensation_pending"] == ["reserve_inventory"]

    with get_connection() as db:
        rows = dict(db.execute(
            "SELECT step_name, status FROM operations "
            "WHERE workflow_id='comp-failure'"
        ).fetchall())

    assert rows["compensate:reserve_inventory"] == "unknown"
    assert rows["compensate:create_order"] == "completed"

    with get_connection() as db:
        reservation_key = db.execute(
            "SELECT idempotency_key FROM operations "
            "WHERE workflow_id='comp-failure' "
            "AND step_name='reserve_inventory'"
        ).fetchone()[0]

    reservation_response = clients["inventory"].get(
        f"/reservations/by-key/{reservation_key}"
    )

    reservation = reservation_response.json()["reservation"]

    assert reservation["status"] == "active"
    assert clients["inventory"].get(
        "/inventory/501"
    ).json()["quantity"] == 8


def test_rerunning_completed_workflow_creates_no_duplicates(clients):
    router = Router(clients)
    workflow_id = "rerun-completed"

    first = run_workflow(
        101, 501, 2, 100.0,
        workflow_id=workflow_id,
        transport=router,
    )

    assert first["status"] == "completed"

    calls_after_first = len(router.calls)

    second = run_workflow(
        101, 501, 2, 100.0,
        workflow_id=workflow_id,
        transport=router,
    )

    assert second["status"] == "completed"
    assert len(router.calls) == calls_after_first

    with get_connection() as db:
        keys = dict(db.execute(
            "SELECT step_name, idempotency_key FROM operations "
            "WHERE workflow_id=?",
            (workflow_id,),
        ).fetchall())

    assert set(keys) == {
        "create_order",
        "reserve_inventory",
        "create_payment",
    }

    order = clients["order"].get(
        f"/orders/by-key/{keys['create_order']}"
    )
    reservation = clients["inventory"].get(
        f"/reservations/by-key/{keys['reserve_inventory']}"
    )
    payment = clients["payment"].get(
        f"/payments/by-key/{keys['create_payment']}"
    )

    assert order.status_code == 200
    assert reservation.status_code == 200
    assert reservation.json()["found"] is True
    assert payment.status_code == 200

    assert clients["inventory"].get(
        "/inventory/501"
    ).json()["quantity"] == 8

    assert len([
        call for call in router.calls
        if call[0] == "POST"
    ]) == 3


def test_lost_payment_response_then_resume_creates_one_payment(clients):
    router = Router(clients, lose_first_response_of=("POST", "/payments"))

    with pytest.raises(RuntimeError):
        run_workflow(1, 501, 1, 100.0, workflow_id="lost-payment",
                     transport=router)

    result = run_workflow(
        1, 501, 1, 100.0,
        workflow_id="lost-payment", transport=router
    )

    assert result["status"] == "completed"
    posts = [c for c in router.calls if c[:2] == ("POST", "/payments")]
    assert len(posts) == 1

    import sqlite3
    service = importlib.import_module("services.payment_service")
    with sqlite3.connect(service.DATABASE_PATH) as db:
        assert db.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 1

    assert clients["inventory"].get("/inventory/501").json()["quantity"] == 9
