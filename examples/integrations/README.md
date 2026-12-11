# Integration kits

One shared, framework-free core (`common.py`) and three thin adapters:

| File | Install | Entry point |
|---|---|---|
| `langchain_tools.py` | `pip install langchain-core` | `make_tools()` |
| `crewai_tools.py` | `pip install crewai` | `make_tools()` |
| `llamaindex_tools.py` | `pip install llama-index-core` | `make_tools()` |

Plus this package (`pip install stallrow-gateway`, or run from a checkout
with `PYTHONPATH=src:examples/integrations`).

`make_tools()` returns three free tools: find, preview and unpaid quote.
Pass your own verified x402 executor and a `Budget` to add the paid call
tool:

```python
from langchain_tools import make_tools, Budget

def my_x402_client(route, payload, max_atomic, source):
    # Your client: re-read the live 402 for route.url, pin network, asset,
    # payTo, scheme and amount (<= max_atomic), sign once, return the JSON.
    # Never auto-retry an ambiguous signed failure.
    ...

tools = make_tools(executor=my_x402_client,
                   budget=Budget(total_atomic=50_000))  # $0.05 session cap
```

Safety, all three kits: quote unpaid before paying, refuse on price drift
or a broken cap, $0.10 per-call and $1.00 session ceilings that can only be
lowered, amounts reserved before execution, allow-listed attribution tags,
no key or signer in this repo. A typical research run (search, two details,
one transcript) is $0.02 at snapshot prices; the live 402 wins.

Honest test status: `common.py` and the adapter wiring are unit-tested in
this repo against stub framework modules and mock executors. The real
LangChain, CrewAI and LlamaIndex packages are not installed in CI, so pin
your framework version and run your own smoke test before production.
