"""Adapter wiring against stub framework modules. No network, no payment.

The real frameworks are not installed here; these tests prove the kits
build the right tools, keep the paid tool out until an executor is
injected, and refuse price drift. See examples/integrations/README.md.
"""
import pathlib
import sys
import types
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "examples" / "integrations"))


def _stub(name, **attrs):
    mod = types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


class _Tool:
    def __init__(self, func=None, fn=None, name=None, description=None):
        self.func, self.name, self.description = func or fn, name, description

    @classmethod
    def from_function(cls, **kw):
        return cls(**kw)

    @classmethod
    def from_defaults(cls, **kw):
        return cls(**kw)


class _BaseTool:
    def __init__(self, **kw):
        pass


_stub("langchain_core"); _stub("langchain_core.tools", StructuredTool=_Tool)
_stub("llama_index"); _stub("llama_index.core")
_stub("llama_index.core.tools", FunctionTool=_Tool)
_stub("crewai"); _stub("crewai.tools", BaseTool=_BaseTool)
_stub("pydantic", PrivateAttr=lambda *a, **k: None)

import common  # noqa: E402
import crewai_tools  # noqa: E402
import langchain_tools  # noqa: E402
import llamaindex_tools  # noqa: E402
from stallrow_gateway.core import Budget, Refused  # noqa: E402


class Kits(unittest.TestCase):
    def test_free_tools_only_by_default(self):
        for mod in (langchain_tools, llamaindex_tools, crewai_tools):
            names = [t.name for t in mod.make_tools()]
            self.assertEqual(names, ["stallrow_find", "stallrow_preview",
                                     "stallrow_quote"], mod)

    def test_paid_tool_needs_executor_and_refuses_drift(self):
        seen = []
        def executor(route, payload, amount, source):
            seen.append(route.id)
            return {"results": []}
        original = common.quote
        try:
            common.quote = lambda r, p: {"within_cap": True,
                                         "matches_snapshot": False,
                                         "amount_atomic": 9999}
            paid = common.make_paid_call(executor, Budget())
            with self.assertRaises(Refused):
                paid("tube-search", '{"query": "x"}')
            self.assertEqual(seen, [])
            common.quote = lambda r, p: {"within_cap": True,
                                         "matches_snapshot": True,
                                         "amount_atomic": 5000}
            out = paid("tube-search", '{"query": "x"}')
            self.assertEqual(out["reserved_atomic"], 5000)
            self.assertEqual(seen, ["tube-search"])
        finally:
            common.quote = original
        for mod in (langchain_tools, llamaindex_tools, crewai_tools):
            self.assertEqual(len(mod.make_tools(executor=executor)), 4, mod)

    def test_free_find_and_preview(self):
        self.assertEqual(len(common.stallrow_find("research")["routes"]), 3)
        self.assertIn("static", common.stallrow_preview("tube-search")["preview_kind"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
