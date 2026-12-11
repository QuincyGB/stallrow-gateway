"""CI guard tests: pure challenge checks, no network."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from x402_ci_guard import check

CFG = {"endpoint_url": "https://svc.example.com/v1/x", "method": "POST",
       "request_json": {}, "network": "eip155:8453", "scheme": "exact",
       "pay_to": "0xABC", "asset": "0xUSDC", "expected_amount_atomic": 5000,
       "max_amount_atomic": 100000, "require_listing_metadata": True,
       "fail_on_warnings": False}
GOOD = {"x402Version": 2,
        "resource": {"url": "https://svc.example.com/v1/x",
                     "description": "A useful endpoint that does one clear job for agents.",
                     "mimeType": "application/json", "serviceName": "Svc",
                     "tags": ["search"]},
        "accepts": [{"scheme": "exact", "network": "eip155:8453",
                     "asset": "0xusdc", "amount": "5000", "payTo": "0xabc"}],
        "extensions": {"bazaar": {"info": {"input": {"method": "POST"},
                       "output": {"example": {}, "schema": {"type": "object"}}}}}}


def clone():
    import copy
    return copy.deepcopy(GOOD)


class Guard(unittest.TestCase):
    def test_pass_case_insensitive_pins(self):
        r = check(402, clone(), CFG)
        self.assertEqual(r["verdict"], "PASS", r)
        self.assertFalse(r["paid"])

    def test_price_and_payto_drift_fail(self):
        c = clone(); c["accepts"][0]["amount"] = "6000"
        self.assertEqual(check(402, c, CFG)["verdict"], "FAIL")
        c = clone(); c["accepts"][0]["payTo"] = "0xOTHER"
        self.assertEqual(check(402, c, CFG)["verdict"], "FAIL")

    def test_non_402_and_missing_listing_fail(self):
        self.assertEqual(check(200, clone(), CFG)["verdict"], "FAIL")
        c = clone(); c["resource"] = {}
        self.assertEqual(check(402, c, CFG)["verdict"], "FAIL")
        soft = dict(CFG, require_listing_metadata=False)
        self.assertEqual(check(402, c, soft)["verdict"], "PASS")

    def test_warnings_and_cap(self):
        c = clone(); c["resource"]["tags"] = ["a"] * 7
        r = check(402, c, CFG)
        self.assertEqual(r["verdict"], "PASS")
        self.assertTrue(any("first" in x for x in r["warnings"]))
        self.assertEqual(check(402, c, dict(CFG, fail_on_warnings=True))["verdict"], "FAIL")
        c = clone(); c["accepts"][0]["amount"] = "200000"
        self.assertEqual(check(402, c, dict(CFG, expected_amount_atomic=None))["verdict"], "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=2)
