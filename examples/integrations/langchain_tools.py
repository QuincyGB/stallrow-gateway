"""LangChain kit.  pip install langchain-core stallrow-gateway

    tools = make_tools()                      # free: find, preview, quote
    tools = make_tools(executor=my_x402_client, budget=Budget(total_atomic=50_000))
"""
from langchain_core.tools import StructuredTool

from common import (DESCRIPTIONS, Budget, make_paid_call, stallrow_find,
                    stallrow_preview, stallrow_quote)

__all__ = ["make_tools", "Budget"]


def make_tools(executor=None, budget=None):
    tools = [
        StructuredTool.from_function(func=stallrow_find, name="stallrow_find",
                                     description=DESCRIPTIONS["find"]),
        StructuredTool.from_function(func=stallrow_preview, name="stallrow_preview",
                                     description=DESCRIPTIONS["preview"]),
        StructuredTool.from_function(func=stallrow_quote, name="stallrow_quote",
                                     description=DESCRIPTIONS["quote"]),
    ]
    if executor is not None:
        tools.append(StructuredTool.from_function(
            func=make_paid_call(executor, budget), name="stallrow_call",
            description=DESCRIPTIONS["call"]))
    return tools
