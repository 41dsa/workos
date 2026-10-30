class WorkOSError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class NotFoundError(WorkOSError):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__("NOT_FOUND", message, status_code=404)


class PermissionDeniedError(WorkOSError):
    def __init__(self, message: str = "Permission denied") -> None:
        super().__init__("PERMISSION_DENIED", message, status_code=403)


class ValidationFailedError(WorkOSError):
    def __init__(self, message: str = "Validation failed", details: dict | None = None) -> None:
        super().__init__("VALIDATION_ERROR", message, status_code=422, details=details)
