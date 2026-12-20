from fastapi import status


class PassException(BaseException):
    """Base pass exception. Messages are user-facing (Polish), as in the user stories."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR


class ClientNotFound(PassException):
    """US-01-04 #6."""

    status_code: int = status.HTTP_404_NOT_FOUND

    def __init__(self, message: str = "Nie znaleziono klienta"):
        super().__init__(message)


class PassTypeNotFound(PassException):
    """Pass type does not exist or is no longer offered."""

    status_code: int = status.HTTP_404_NOT_FOUND

    def __init__(self, message: str = "Nie znaleziono rodzaju karnetu"):
        super().__init__(message)


class ActivePassExists(PassException):
    """US-01-04 #3, BR-01-03: one pass per billing period (PO decision sfv-10)."""

    status_code: int = status.HTTP_409_CONFLICT

    def __init__(self, message: str = "Klient ma już karnet w tym okresie"):
        super().__init__(message)


class ClientPassNotFound(PassException):
    status_code: int = status.HTTP_404_NOT_FOUND

    def __init__(self, message: str = "Nie znaleziono karnetu"):
        super().__init__(message)


class TopUpRefused(PassException):
    """US-01-08: extra entries only for a used-up, still valid quantity pass."""

    status_code: int = status.HTTP_409_CONFLICT


class InvalidValidityPeriod(PassException):
    """US-01-04 #4."""

    status_code: int = status.HTTP_422_UNPROCESSABLE_CONTENT

    def __init__(self, message: str = "Niepoprawny okres ważności"):
        super().__init__(message)


class PassCheckFailed(PassException):
    """Base for reasons a client cannot book a class with their pass (US-01-06)."""

    status_code: int = status.HTTP_409_CONFLICT


class NoActivePass(PassCheckFailed):
    """US-01-06 #3."""

    def __init__(self, message: str = "Nie masz aktywnego karnetu"):
        super().__init__(message)


class PassDoesNotCoverDate(PassCheckFailed):
    """US-01-06 #4, BR-01-04."""

    def __init__(self, message: str = "Karnet nie obejmuje tej daty"):
        super().__init__(message)


class NoEntriesLeft(PassCheckFailed):
    """US-01-06 #5, BR-01-05."""

    def __init__(self, message: str = "Brak wolnych wejść na karnecie"):
        super().__init__(message)
