"""Allow-listed attribution tag for Verdict Row calls (client side only).

Send as the X-VerdictRow-Source header. Tags name a shelf/skill/CI job,
never a person: no emails, wallet addresses, queries, or free text.
Server-side ledger recording is separate; an unknown tag must never
change price, terms, or whether a call is served.
"""
import re

HEADER = "X-VerdictRow-Source"
ALLOWED = {
    "skill-youtube-research", "skill-x402-endpoint-watch", "skill-gateway",
    "github-action", "npm-client", "pypi-client", "mcp", "agentcash",
    "langchain", "crewai", "llamaindex", "ci", "direct",
}
_PATTERN = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")

def source_header(tag: str) -> dict:
    if tag not in ALLOWED or not _PATTERN.match(tag):
        raise ValueError(f"source tag not allow-listed: {tag!r}")
    return {HEADER: tag}

if __name__ == "__main__":
    assert source_header("skill-youtube-research")[HEADER] == "skill-youtube-research"
    for bad in ("", "a@b.com", "0xabc", "Skill X", "unknown-shelf"):
        try:
            source_header(bad); raise AssertionError(bad)
        except ValueError:
            pass
    print("source_tag ok")
