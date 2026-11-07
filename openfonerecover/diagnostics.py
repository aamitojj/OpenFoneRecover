"""Future read-only diagnostics boundary, deliberately not an active device API."""
from typing import Protocol


class DiagnosticsProvider(Protocol):
    def read_report(self, device_id: str) -> dict:
        """Future adapters must document trust, service and OS prerequisites."""
        ...
