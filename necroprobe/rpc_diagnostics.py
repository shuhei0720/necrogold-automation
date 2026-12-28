"""認証済み遠隔エラーを固定分類へ縮約する。本文・任意dataは保持しない。"""
from .validation import ProbeError
from .start_admission126 import classify as classify_start_admission, REASONS as START_ADMISSION_REASONS
from . import storage_admission127 as storage_admission

def valid_rpc_code(value):
    return type(value) is int and -2147483648 <= value <= 2147483647


class RemoteRpcError(ProbeError):
    """既存codeを保ち、固定分類だけを属性へ載せる。自由文は保持しない。"""

    def __init__(self, rpc_code, category, error_shape_valid, *, admission_reason=None, start_storage_diagnostic=None):
        super().__init__("rpc_error")
        self.rpc_code = rpc_code
        self.category = category
        self.error_shape_valid = error_shape_valid
        self.admission_reason = (admission_reason if type(admission_reason) is str
            and admission_reason in START_ADMISSION_REASONS else None)
        self.start_storage_diagnostic = (storage_admission.validate(start_storage_diagnostic)
            if rpc_code == -32095 and error_shape_valid is True
            and self.admission_reason == 'cycle_start_storage_unavailable' else None)


def remote_error(response, method, params):
    """MAC・応答ID照合済みの応答専用。未知キーと自由文は返さない。"""
    error = response.get("error")
    code = error.get("code") if type(error) is dict else None
    code = code if valid_rpc_code(code) else None
    valid = (type(error) is dict and code is not None and type(error.get("message")) is str
             and "result" not in response)
    if not valid:
        return RemoteRpcError(code, "malformed_remote_error", False)
    admission_reason = classify_start_admission(method, params, code, error["message"])
    return RemoteRpcError(code, "unclassified", True, admission_reason=admission_reason,
        start_storage_diagnostic=(storage_admission.parse(error.get('data'))
            if admission_reason == 'cycle_start_storage_unavailable' else None))
