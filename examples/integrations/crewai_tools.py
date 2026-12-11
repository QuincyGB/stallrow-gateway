"""CrewAI kit.  pip install crewai stallrow-gateway

    tools = make_tools()                      # free: find, preview, quote
    tools = make_tools(executor=my_x402_client, budget=Budget(total_atomic=50_000))
"""
from typing import Any

from crewai.tools import BaseTool
from pydantic import PrivateAttr

from common import (DESCRIPTIONS, Budget, make_paid_call, stallrow_find,
                    stallrow_preview, stallrow_quote)

__all__ = ["make_tools", "Budget"]


class StallRowFindTool(BaseTool):
    name: str = "stallrow_find"
    description: str = DESCRIPTIONS["find"]

    def _run(self, job: str = "") -> dict:
        return stallrow_find(job)


class StallRowPreviewTool(BaseTool):
    name: str = "stallrow_preview"
    description: str = DESCRIPTIONS["preview"]

    def _run(self, route: str) -> dict:
        return stallrow_preview(route)


class StallRowQuoteTool(BaseTool):
    name: str = "stallrow_quote"
    description: str = DESCRIPTIONS["quote"]

    def _run(self, route: str, payload_json: str = "{}") -> dict:
        return stallrow_quote(route, payload_json)


class StallRowCallTool(BaseTool):
    name: str = "stallrow_call"
    description: str = DESCRIPTIONS["call"]
    _paid: Any = PrivateAttr()

    def __init__(self, executor, budget=None, **kwargs):
        super().__init__(**kwargs)
        self._paid = make_paid_call(executor, budget)

    def _run(self, route: str, payload_json: str = "{}") -> dict:
        return self._paid(route, payload_json)


def make_tools(executor=None, budget=None):
    tools = [StallRowFindTool(), StallRowPreviewTool(), StallRowQuoteTool()]
    if executor is not None:
        tools.append(StallRowCallTool(executor, budget))
    return tools
