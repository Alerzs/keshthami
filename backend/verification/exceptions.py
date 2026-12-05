from rest_framework.exceptions import APIException


class CheckFailed(APIException):
    def __init__(self, stage, code, detail, *, status_code=400):
        self.status_code = status_code
        super().__init__({'stage': stage, 'code': code, 'detail': detail})
