class LLMError(Exception):
    """Base exception for any errors created in downloading."""

    msg: str | None = None

    def __init__(self, msg: str | None = None):
        if msg is not None:
            self.msg = msg
        elif self.msg is None:
            self.msg = type(self).__name__
        super().__init__(self.msg)


class NoTokenError(LLMError):
    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or "No API Key Found")


class APICallFailedError(LLMError):
    pass


class TooFastError(APICallFailedError):
    pass


class RanOutOfMoneyError(APICallFailedError):
    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or "Ran out of money")
