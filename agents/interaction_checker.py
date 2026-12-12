import os
from google.adk.agents import LlmAgent
from pydantic import BaseModel, Field

from tools.openfda_mcp import search_adverse_events, search_drug_label_interactions
from tools.search_mcp import web_search_tool
from models.local_mock import LocalMockModel
import config

class InteractionResult(BaseModel):
    drug_a: str
    drug_b: str
    has_interaction: bool
    fda_label: dict = Field(default_factory=dict)
    openfda: dict = Field(default_factory=dict)
    source: str
    api_failed: bool = False

class InteractionList(BaseModel):
    interactions: list[InteractionResult]

INTERACTION_CHECKER_PROMPT = (
    "You are a medical interaction checker. You will be provided with a list of drug names. "
    "For EVERY possible pairwise combination of drugs in the list, you must check for interactions. "
    "First, use the search_drug_label_interactions tool to check official FDA prescribing labels via OpenFDA. "
    "Then, use the search_adverse_events tool to check OpenFDA FAERS adverse event reports. "
    "Merge the results. If no structured data is found, fallback to web_search_tool. "
    "If any of your tool calls to OpenFDA indicate that the API failed (e.g. they return api_failed=true), you MUST include api_failed=true in the result for that interaction pair. "
    "Return a structured list of interactions."
)

interaction_checker_agent = LlmAgent(
    name="interaction_checker",
    model=LocalMockModel() if not config.USE_REAL_LLM else "gemini-2.0-flash",
    instruction=INTERACTION_CHECKER_PROMPT,
    output_schema=InteractionList,
    tools=[search_drug_label_interactions, search_adverse_events, web_search_tool],
    description="Checks for drug-drug interactions pairwise using OpenFDA Drug Labels, OpenFDA Adverse Events, and Web Search."
)

def check_interactions(drug_names: list[str]) -> list[dict]:
    import itertools
    results = []
    pairs = list(itertools.combinations(drug_names, 2))
    for a, b in pairs:
        label_result = search_drug_label_interactions(a, b)
        fda_result = search_adverse_events(a, b)
        
        interaction = {
            "drug_a": a,
            "drug_b": b,
            "has_interaction": label_result.get("has_interaction", False) or len(fda_result.get("reactions", [])) > 0,
            "fda_label": label_result,
            "openfda": fda_result,
            "source": "Deterministic Pipeline",
            "api_failed": label_result.get("api_failed", False) or fda_result.get("api_failed", False)
        }
        results.append(interaction)
    return results
