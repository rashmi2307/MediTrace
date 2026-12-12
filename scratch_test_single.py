import asyncio
import json
import requests
import tools.rxnav_mcp as rxnav_mcp

# Pre-populate cache so we simulate what the user might have done
rxnav_mcp._RXCUI_CACHE["ibuprofen"] = "5640"

# Mock requests.get to always raise ConnectionError
def mocked_get(*args, **kwargs):
    raise requests.exceptions.ConnectionError("No internet connection")
requests.get = mocked_get

from agents.orchestrator import run_meditrace

async def test_single_drug():
    print("Testing offline run_meditrace with 1 cached RxCUI...")
    report = await run_meditrace("ibuprofen", "test_user", "test_session")
    print("--- GENERATED REPORT ---")
    print(report)

if __name__ == "__main__":
    asyncio.run(test_single_drug())
