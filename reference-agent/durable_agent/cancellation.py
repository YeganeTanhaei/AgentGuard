"""Cancellation support — explicit cancellation events, not SIGINT."""

import threading
import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Callable, Any
from enum import Enum


class CancellationReason(Enum):
    """Why cancellation was requested."""
    USER_REQUESTED = "user_requested"
    TIMEOUT = "timeout"
    ERROR = "error"
    SYSTEM = "system"


@dataclass
class CancellationEvent:
    """A typed cancellation event."""

    run_id: str
    timestamp: str
    reason: CancellationReason
    message: Optional[str] = None
    step: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "reason": self.reason.value,
            "message": self.message,
            "step": self.step
        }


class CancellationToken:
    """Thread-safe cancellation token for cooperative cancellation."""

    def __init__(self, run_id: str):
        self.run_id = run_id
        self._cancelled = False
        self._event: Optional[CancellationEvent] = None
        self._lock = threading.Lock()
        self._callbacks: list[Callable[[CancellationEvent], None]] = []

    def cancel(self, reason: CancellationReason = CancellationReason.USER_REQUESTED,
               message: Optional[str] = None, step: Optional[int] = None):
        """Request cancellation."""
        with self._lock:
            if self._cancelled:
                return  # Already cancelled

            self._cancelled = True
            self._event = CancellationEvent(
                run_id=self.run_id,
                timestamp=datetime.now(timezone.utc).isoformat(),
                reason=reason,
                message=message,
                step=step
            )

            # Notify callbacks
            for callback in self._callbacks:
                try:
                    callback(self._event)
                except Exception:
                    pass  # Don't let callback errors block cancellation

    def is_cancelled(self) -> bool:
        """Check if cancellation was requested."""
        with self._lock:
            return self._cancelled

    def get_event(self) -> Optional[CancellationEvent]:
        """Get the cancellation event if cancelled."""
        with self._lock:
            return self._event

    def on_cancel(self, callback: Callable[[CancellationEvent], None]):
        """Register a callback to be called on cancellation."""
        with self._lock:
            if self._cancelled and self._event:
                callback(self._event)
            else:
                self._callbacks.append(callback)

    def raise_if_cancelled(self):
        """Raise an exception if cancelled (for cooperative cancellation)."""
        if self.is_cancelled():
            event = self.get_event()
            raise CancellationException(
                f"Operation cancelled: {event.reason.value}",
                event
            )

    @classmethod
    def from_event(cls, event: CancellationEvent) -> "CancellationToken":
        """Create a token from a deserialized event."""
        token = cls(event.run_id)
        token._cancelled = True
        token._event = event
        return token


class CancellationException(Exception):
    """Exception raised when an operation is cancelled."""

    def __init__(self, message: str, event: CancellationEvent):
        super().__init__(message)
        self.event = event


async def with_cancellation_timeout(
    coro,
    timeout_seconds: float,
    token: CancellationToken
) -> Any:
    """Run a coroutine with a timeout that triggers cancellation."""
    try:
        return await asyncio.wait_for(coro, timeout=timeout_seconds)
    except asyncio.TimeoutError:
        token.cancel(
            reason=CancellationReason.TIMEOUT,
            message=f"Operation timed out after {timeout_seconds}s"
        )
        raise CancellationException(
            f"Timeout after {timeout_seconds}s",
            token.get_event()
        )
