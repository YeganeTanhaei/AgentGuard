"""Every test gets its own throw-away ledger database (no state leakage)."""
import pytest


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTGUARD_DB", str(tmp_path / "test.db"))
    from database.database import initialize_database
    initialize_database()
    yield
