"""Unpaid only: prints terms, never signs."""
from stallrow_gateway.core import find, preview, quote

print(find("research"))
print(preview("tube-search"))
print(quote("tube-search", {"query": "x402 payments tutorial", "max_results": 5}))
