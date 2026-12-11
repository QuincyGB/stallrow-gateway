"""Mock/unpaid tests only. No network, key, signer or paid call."""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

from stallrow_gateway.catalog import JOBS, ROUTES
from stallrow_gateway.core import Budget, Refused, call, find, preview, quote
from stallrow_gateway.server import TOOLS, handle
from stallrow_gateway.workflows import listing_repair, pre_payment_guard, research


def executor_from(replies, seen=None):
    def run(route, payload, amount, source):
        if seen is not None:
            seen.append((route.id, amount, source))
        return replies[route.id]
    return run


class Gateway(unittest.TestCase):
    def test_small_door(self):
        self.assertEqual(len(JOBS), 4)
        self.assertEqual(len(ROUTES), 15)
        self.assertLessEqual(max(r.expected_atomic for r in ROUTES.values()), 100_000)
        self.assertEqual({r.job for r in ROUTES.values()}, set(JOBS))

    def test_find_preview_free(self):
        self.assertEqual(len(find("research")["routes"]), 3)
        p = preview("tube-search")
        self.assertIn("static", p["preview_kind"])
        self.assertNotIn("0x", json.dumps(p))

    def test_quote_unpaid_mock(self):
        seen = {}
        def transport(method, url, payload, headers):
            seen.update(method=method, headers=headers)
            return 402, {}, {"accepts": [{"amount": "5000", "network": "eip155:8453",
                                           "scheme": "exact", "asset": "USDC",
                                           "payTo": "present-in-mock"}]}
        q = quote("tube-search", {"query": "x"}, transport=transport)
        self.assertEqual(seen["headers"], {})
        self.assertTrue(q["within_cap"] and q["matches_snapshot"])

    def test_quote_refuses_non_402_and_big_cap(self):
        with self.assertRaises(Refused):
            quote("tube-search", {"query": "x"},
                  transport=lambda *a: (200, {}, {}))
        with self.assertRaises(Refused):
            quote("tube-search", {"query": "x"}, max_atomic=100_001,
                  transport=lambda *a: (402, {}, {}))

    def test_caps_and_attribution(self):
        with self.assertRaises(Refused):
            Budget(total_atomic=1_000_001)
        b = Budget(total_atomic=10_000)
        with self.assertRaises(Refused):
            call("tube-search", {"query": "x"}, b, executor=lambda *a: {},
                 source="someone@example.com")
        call("tube-search", {"query": "x"}, b, executor=lambda *a: {"ok": True})
        call("tube-search", {"query": "x"}, b, executor=lambda *a: {"ok": True})
        with self.assertRaises(Refused):
            call("tube-search", {"query": "x"}, b, executor=lambda *a: {})

    def test_no_executor_never_pays(self):
        with self.assertRaises(Refused):
            call("recheck", {"url": "https://example.com"}, Budget())

    def test_research_stops(self):
        seen = []
        ex = executor_from({"tube-search": {"results": [{"video_id": "a"}]},
                            "video-details": {"captions_available": False}}, seen)
        out = research("q", Budget(), ex)
        self.assertEqual(out["status"], "DONE")
        self.assertEqual([s[0] for s in seen], ["tube-search", "video-details"])

    def test_guard_avoid_buys_nothing_more(self):
        seen = []
        out = pre_payment_guard("https://example.com", Budget(),
                                executor_from({"guard": {"verdict": "AVOID"}}, seen))
        self.assertEqual(out["decision"], "STOP")
        self.assertEqual(len(seen), 1)

    def test_listing_needs_real_sample(self):
        out = listing_repair("https://example.com", None, Budget(),
                             executor_from({"listing-grade": {"score": 40}}))
        self.assertEqual(out["status"], "STOP_NEEDS_REAL_SAMPLE")

    def test_mcp_protocol_and_schemas(self):
        init = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init["result"]["serverInfo"]["name"], "stallrow-gateway")
        listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(listed["result"]["tools"]), 5)
        self.assertTrue(all(t["inputSchema"]["type"] == "object" for t in TOOLS))
        refused = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                          "params": {"name": "stallrow_call", "arguments": {
                              "route": "recheck", "payload": {"url": "https://e.example"}}}})
        self.assertTrue(refused["result"]["isError"])

    def test_schema_file_matches(self):
        path = pathlib.Path(__file__).resolve().parents[1] / "schemas" / "mcp-tools.json"
        self.assertEqual(json.loads(path.read_text())["tools"], TOOLS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
