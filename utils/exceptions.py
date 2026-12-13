"""Custom application exceptions."""


class ServiceUnavailableError(Exception):
    """Raised when an external service is unavailable."""

    def __init__(self, service: str) -> None:
        self.service = service
        super().__init__(f"Service {service} is unavailable.")