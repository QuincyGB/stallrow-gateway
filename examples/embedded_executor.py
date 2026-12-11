"""Shape of buyer-side wiring. The executor is YOUR verified x402 client:
pin network/asset/payTo/scheme/amount from the live 402, sign once, and
never auto-retry an ambiguous signed failure. This example refuses."""
from stallrow_gateway.core import Budget
from stallrow_gateway.workflows import research

def my_executor(route, payload, max_atomic, source):
    raise SystemExit("wire your own verified capped x402 client here")

if __name__ == "__main__":
    research("x402 payments tutorial", Budget(total_atomic=50_000), my_executor)
