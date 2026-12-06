class FortniteAPIError(Exception):
    def __init__(self, status: int, error_id: str | None = None) -> None:
        self.status = status
        self.error_id = error_id
        super().__init__(
            f"Fortnite API returned HTTP {status} ({error_id or 'unknown error'})"
        )


class NotFound(FortniteAPIError):
    def __init__(self, error_id: str | None = None) -> None:
        super().__init__(404, error_id)


class Forbidden(FortniteAPIError):
    def __init__(self, error_id: str | None = None) -> None:
        super().__init__(403, error_id)
