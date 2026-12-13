"""Idempotent tool wrappers for HTTP, database, and filesystem operations."""

import hashlib
import json
from pathlib import Path
from typing import Any, Optional
from datetime import datetime, timezone

from ..cancellation import CancellationToken


class IdempotentHTTPTool:
    """Idempotent HTTP tool — wraps httpx with idempotency enforcement."""

    def __init__(self, base_url: str = ""):
        self.base_url = base_url
        self._cache: dict[str, Any] = {}

    def __call__(self, arguments: dict[str, Any], token: CancellationToken) -> Any:
        """Execute HTTP request with idempotency."""
        token.raise_if_cancelled()

        method = arguments.get("method", "GET")
        url = arguments.get("url", "")
        headers = arguments.get("headers", {})
        body = arguments.get("body")

        # Check idempotency cache for safe methods
        cache_key = f"{method}:{url}:{json.dumps(body or {}, sort_keys=True)}"
        if method in ("GET", "HEAD", "OPTIONS") and cache_key in self._cache:
            return self._cache[cache_key]

        # Simulate HTTP call (in real impl, use httpx)
        token.raise_if_cancelled()

        # Mock response
        result = {
            "status": 200,
            "url": url,
            "method": method,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "body": {"mock": "response"}
        }

        if method in ("GET", "HEAD", "OPTIONS"):
            self._cache[cache_key] = result

        return result


class IdempotentDatabaseTool:
    """Idempotent database tool — ensures writes are not duplicated."""

    def __init__(self, connection_string: str = ""):
        self.connection_string = connection_string
        self._executed: set[str] = set()

    def __call__(self, arguments: dict[str, Any], token: CancellationToken) -> Any:
        """Execute database operation with idempotency."""
        token.raise_if_cancelled()

        operation = arguments.get("operation", "insert")
        table = arguments.get("table", "")
        data = arguments.get("data", {})
        where = arguments.get("where")

        # Generate operation hash for idempotency
        op_hash = hashlib.sha256(
            f"{operation}:{table}:{json.dumps(data, sort_keys=True)}".encode()
        ).hexdigest()[:16]

        if op_hash in self._executed:
            return {"status": "skipped", "reason": "already_executed", "op_hash": op_hash}

        token.raise_if_cancelled()

        # Simulate database operation
        result = {
            "status": "success",
            "operation": operation,
            "table": table,
            "rows_affected": 1,
            "op_hash": op_hash,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        if operation in ("INSERT", "UPDATE", "DELETE"):
            self._executed.add(op_hash)

        return result


class IdempotentFilesystemTool:
    """Idempotent filesystem tool — safe file operations."""

    def __init__(self, base_path: str | Path = "."):
        self.base_path = Path(base_path)
        self._executed: set[str] = set()

    def __call__(self, arguments: dict[str, Any], token: CancellationToken) -> Any:
        """Execute filesystem operation with idempotency."""
        token.raise_if_cancelled()

        operation = arguments.get("operation", "write")
        path = arguments.get("path", "")
        content = arguments.get("content")

        # Generate operation hash
        content_hash = hashlib.sha256(
            (content or "").encode()
        ).hexdigest()[:16]
        op_hash = hashlib.sha256(
            f"{operation}:{path}:{content_hash}".encode()
        ).hexdigest()[:16]

        if op_hash in self._executed:
            return {"status": "skipped", "reason": "already_executed", "op_hash": op_hash}

        token.raise_if_cancelled()

        # Execute operation
        full_path = self.base_path / path

        if operation == "write":
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content or "")
        elif operation == "delete" and full_path.exists():
            full_path.unlink()

        self._executed.add(op_hash)

        return {
            "status": "success",
            "operation": operation,
            "path": str(full_path),
            "op_hash": op_hash,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


# Convenience constructors
http_tool = IdempotentHTTPTool()
database_tool = IdempotentDatabaseTool()
filesystem_tool = IdempotentFilesystemTool()
