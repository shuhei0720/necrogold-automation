"""An authenticated error of the phone keeps its code and never its text."""
import base64
import json
import unittest

from necroprobe.crypto import Crypto, mac, python_xor
from necroprobe.validation import ProbeError
from test_protocol import KEY, TOK
from timer_support import TimerTestCase

NO_MATCH = "No element matching label/id 'PRIVATE'"


def decode_request(body):
    envelope = json.loads(body)
    nonce = bytes.fromhex(envelope["nonce"])
    request = json.loads(python_xor(mac(KEY, b"loopctrl-v1|enc-req" + nonce), nonce,
                                  base64.b64decode(envelope["ct"])))
    return nonce, request


def seal(body, fields, *, wrong_id=False, corrupt_mac=False, plain=None):
    nonce, request = decode_request(body)
    response = dict(jsonrpc="2.0", id=request["id"] + 1 if wrong_id else request["id"])
    response.update(fields)
    raw = json.dumps(response, ensure_ascii=False).encode() if plain is None else plain
    cipher = python_xor(mac(KEY, b"loopctrl-v1|enc-resp" + nonce), nonce, raw)
    tag = mac(mac(KEY, b"loopctrl-v1|mac" + nonce), b"resp" + nonce + cipher).hex()
    return json.dumps({"ct": base64.b64encode(cipher).decode(), "tag": "00" * 32 if corrupt_mac else tag}).encode()


class RpcDiagnosticTests(TimerTestCase):
    def error(self, error, *, fields=None, **options):
        transport = lambda body, timeout: seal(body, dict({"error": error}, **(fields or {})), **options)
        with self.assertRaises(ProbeError) as caught:
            self.client(transport, KEY, TOK, crypto=Crypto(native=False)).call("device_info")
        return caught.exception

    def test_a_valid_error_keeps_the_code_and_not_the_text(self):
        exc = self.error({"code": -32602, "message": NO_MATCH, "data": "PRIVATE"})
        self.assertEqual(("rpc_error", -32602, "unclassified", True),
                         (exc.code, exc.rpc_code, exc.category, exc.error_shape_valid))
        self.assertNotIn("PRIVATE", str(vars(exc)) + str(exc))

    def test_invalid_error_schema_has_fixed_category_and_sanitized_optional_code(self):
        errors = [None, [], "PRIVATE", True, {}, {"message": NO_MATCH}]
        errors += [{"code": code, "message": NO_MATCH} for code in (True, False, 1.0, "-32602", None, 2147483648, -2147483649)]
        errors += [{"code": -32602, "message": message} for message in (None, True, 1, [], {})]
        errors += [{"code": -32602}]
        for error in errors:
            with self.subTest(error=error):
                exc = self.error(error)
                expected = -32602 if type(error) is dict and type(error.get("code")) is int and error["code"] == -32602 else None
                self.assertEqual("malformed_remote_error", getattr(exc, "category", None))
                self.assertEqual(expected, getattr(exc, "rpc_code", None))
                self.assertIs(False, getattr(exc, "error_shape_valid", None))

    def test_result_and_error_coexistence_is_malformed_even_with_valid_code(self):
        exc = self.error({"code": -32602, "message": NO_MATCH}, fields={"result": {"exists": True}})
        self.assertEqual("malformed_remote_error", getattr(exc, "category", None))
        self.assertEqual(-32602, getattr(exc, "rpc_code", None))
        self.assertIs(False, getattr(exc, "error_shape_valid", None))

    def test_bad_mac_and_wrong_id_remain_transport_errors_with_no_remote_detail(self):
        for options, expected in (({"corrupt_mac": True}, "response_mac_mismatch"), ({"wrong_id": True}, "response_id_mismatch")):
            exc = self.error({"code": -32602, "message": NO_MATCH}, **options)
            self.assertEqual(expected, exc.code)
            self.assertFalse(hasattr(exc, "rpc_code"))
            self.assertFalse(hasattr(exc, "category"))

    def test_invalid_json_and_http_failure_are_not_remote_errors(self):
        exc = self.error({}, plain=b"not json PRIVATE")
        self.assertEqual("invalid_json", exc.code)
        self.assertFalse(hasattr(exc, "rpc_code"))
        def failed(*_):
            raise ProbeError("http_status_503")
        client = self.client(failed, KEY, TOK, crypto=Crypto(native=False))
        with self.assertRaises(ProbeError) as caught:
            client.call("device_info")
        self.assertEqual("http_status_503", caught.exception.code)
        self.assertFalse(hasattr(caught.exception, "rpc_code"))

    def test_success_dictionary_and_invalid_result_contract_remain_unchanged(self):
        for result in ({"ok": True}, None, [], "PRIVATE", True):
            client = self.client(lambda body, timeout: seal(body, {"result": result}), KEY, TOK, crypto=Crypto(native=False))
            if type(result) is dict:
                reply = client.call("device_info")
                self.assertEqual(result, reply.result)
                self.assertIn("response_end_ns", reply.timings)
            else:
                with self.assertRaises(ProbeError) as caught:
                    client.call("device_info")
                self.assertEqual("rpc_result_type", caught.exception.code)


if __name__ == "__main__":
    unittest.main()
