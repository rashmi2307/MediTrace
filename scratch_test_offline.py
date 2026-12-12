import asyncio
import json
import requests

# Mock requests.get to always raise ConnectionError
def mocked_get(*args, **kwargs):
    raise requests.exceptions.ConnectionError("No internet connection")
requests.get = mocked_get

from agents.orchestrator import run_meditrace

async def test_offline():
    print("Testing offline run_meditrace...")
    report = await run_meditrace("ibuprofen, metformin", "test_user", "test_session")
    print("--- GENERATED REPORT ---")
    print(report)

if __name__ == "__main__":
    asyncio.run(test_offline())
