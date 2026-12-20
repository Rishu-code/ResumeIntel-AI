from rest_framework.exceptions import APIException


class CoverLetterError(APIException):
    def __init__(self, code: str, status_code: int, message: str) -> None:
        self.error_code = code
        self.status_code = status_code
        self.default_detail = message
        super().__init__(detail=message, code=code)
