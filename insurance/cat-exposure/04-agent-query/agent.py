"""
Catastrophe exposure agent: Ollama tool-call loop over the cat context graph.
Translates natural-language questions into SPARQL, runs them against rdflib,
and returns answers grounded in the ontology.

Usage:
    python cat-exposure/04-agent-query/agent.py
    python cat-exposure/04-agent-query/agent.py "What is total gross TIV for hurricane in Florida?"
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

ROOT    = Path(__file__).resolve().parents[3]
TTL_IN  = ROOT / "insurance" / "cat-exposure" / "03-context-graph" / "cat-context.ttl"

sys.path.insert(0, str(ROOT / "_shared"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.cat_exposure.agent")

import ollama       # noqa: E402
from rdflib import Graph  # noqa: E402

MODEL    = "qwen2.5"
MAX_ITER = 6

PREFIXES = """\
PREFIX cat:  <http://ontology-foundry.io/cat-exposure#>
PREFIX data: <http://ontology-foundry.io/cat-exposure/data#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_sparql",
            "description": (
                "Execute a SPARQL SELECT query against the cat-exposure context graph. "
                "Returns a JSON list of result rows. "
                "Always prepend the standard PREFIXES — do not redeclare them in the query body."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type":        "string",
                        "description": "A SPARQL SELECT query WITHOUT prefix declarations.",
                    }
                },
                "required": ["query"],
            },
        },
    }
]


# ── SPARQL tool ───────────────────────────────────────────────────────────────

def run_sparql(graph: Graph, query: str) -> str:
    """
    Execute a SPARQL query against the rdflib graph.

    Args:
        graph: the loaded cat-exposure context graph
        query: SPARQL SELECT body (no prefix declarations)
    Returns:
        JSON string of result rows, or error message
    """
    full_query = PREFIXES + "\n" + query
    try:
        results = graph.query(full_query)
        rows = [
            {str(var): str(row[var]) for var in results.vars if row[var] is not None}
            for row in results
        ]
        return json.dumps(rows, indent=2)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


# ── system prompt ─────────────────────────────────────────────────────────────

def _system_prompt() -> str:
    schema_ttl = (
        ROOT / "insurance" / "cat-exposure" / "02-ontology" / "catastrophe.ttl"
    ).read_text()

    return f"""You are a catastrophe exposure analyst agent.
You answer questions about an insurance portfolio by running SPARQL queries against an RDF knowledge graph.

## Ontology (OWL 2 + SKOS + SHACL)

{schema_ttl}

## URI quick-reference

### Named instances in the schema (prefix cat:)
Perils:
  cat:Peril_Hurricane  cat:Peril_Earthquake  cat:Peril_Flood
  cat:Peril_Wildfire   cat:Peril_Windstorm

Geocode status:
  cat:GS_Confirmed  cat:GS_Rooftop  cat:GS_Parcel  cat:GS_Unconfirmed

Return periods:
  cat:RP_100yr  cat:RP_250yr  cat:RP_500yr

Construction classes:
  cat:CC_WoodFrame  cat:CC_SteelMomentFrame  cat:CC_MasonryNonDuctile  cat:CC_RCShearWall

Occupancy types:
  cat:OT_Residential  cat:OT_Commercial  cat:OT_Industrial  cat:OT_Hospitality

### Data instances in the context graph (prefix data:)
PerilZones:
  data:Zone_FL_Hurricane  (Florida Hurricane, peril=cat:Peril_Hurricane, territory="FL")
  data:Zone_CA_Earthquake (California Earthquake, peril=cat:Peril_Earthquake, territory="CA")
  data:Zone_TX_Windstorm  (Texas Gulf Windstorm, peril=cat:Peril_Windstorm, territory="TX")

Risk objects: data:RK_FL_001 … data:RK_FL_015, data:RK_CA_001 … data:RK_CA_006, data:RK_TX_001 … data:RK_TX_004
Cat model KPIs: data:KPI_FL_HU_100, data:KPI_FL_HU_250, data:KPI_FL_HU_500, etc.
Cat XL treaties: data:CXLT_FL_HU_L1, data:CXLT_FL_HU_L2

## Monetary units
All TIV, replacementValue, pmlGross, pmlNet, retention, treatyLimit values are in USD thousands.
When reporting sums or values, say "USD thousands" or convert to millions if more readable.

## SPARQL examples

### Example 1 — total gross TIV for Florida hurricane
SELECT (SUM(?tiv) AS ?grossTIV) WHERE {{
    ?risk a cat:RiskObject ;
          cat:inPerilZone data:Zone_FL_Hurricane ;
          cat:tiv ?tiv .
}}

### Example 2 — 1-in-250yr PML for Florida hurricane
SELECT ?pmlGross ?pmlNet WHERE {{
    ?kpi a cat:CatModelKPI ;
         cat:kpiForZone data:Zone_FL_Hurricane ;
         cat:returnPeriod cat:RP_250yr ;
         cat:pmlGross ?pmlGross ;
         cat:pmlNet ?pmlNet .
}}

### Example 3 — risk objects with unconfirmed geocode
SELECT ?riskId ?territory WHERE {{
    ?risk a cat:RiskObject ;
          cat:riskId ?riskId ;
          cat:geocodeStatus cat:GS_Unconfirmed ;
          cat:inPerilZone ?zone .
    ?zone cat:zoneTerritory ?territory .
}}

### Example 4 — TIV by zone
SELECT ?territory (SUM(?tiv) AS ?totalTIV) WHERE {{
    ?risk a cat:RiskObject ;
          cat:tiv ?tiv ;
          cat:inPerilZone ?zone .
    ?zone cat:zoneTerritory ?territory .
}}
GROUP BY ?territory
ORDER BY DESC(?totalTIV)

## Rules
1. Always use run_sparql — do NOT answer from the schema alone.
2. Never invent URIs. Use only the ones listed in the quick-reference or returned by a prior query.
3. The geocode SHACL guardrail means Unconfirmed risks should be excluded from TIV totals in a production run; flag them if present.
4. PML values are pre-seeded read-only KPIs from an external cat model — do not attempt to compute them.
5. Report monetary values clearly: state USD thousands or convert to millions for readability.
"""


# ── agent loop ────────────────────────────────────────────────────────────────

def ask(question: str, graph: Graph) -> str:
    """
    Run the Ollama tool-call agent loop for a natural-language question.

    Args:
        question: free-text question about the cat exposure portfolio
        graph: loaded cat-exposure context graph
    Returns:
        final answer string
    """
    messages = [
        {"role": "system",  "content": _system_prompt()},
        {"role": "user",    "content": question},
    ]
    log.info("Q: %s", question)

    for iteration in range(MAX_ITER):
        response = ollama.chat(model=MODEL, messages=messages, tools=TOOLS)
        msg = response.message
        messages.append({"role": "assistant", "content": msg.content, "tool_calls": msg.tool_calls})

        if not msg.tool_calls:
            log.info("A: %s", msg.content)
            return msg.content

        for tc in msg.tool_calls:
            if tc.function.name == "run_sparql":
                args  = tc.function.arguments
                query = args.get("query", args) if isinstance(args, dict) else str(args)
                log.debug("SPARQL [iter %d]:\n%s", iteration + 1, query)
                result = run_sparql(graph, query)
                log.debug("Result: %s", result[:300])
                messages.append({
                    "role":    "tool",
                    "content": result,
                })

    return "Max iterations reached without a final answer."


# ── demo questions ────────────────────────────────────────────────────────────

DEMO_QUESTIONS = [
    "What is our total gross TIV for hurricane peril in Florida?",
    "What is the 1-in-250-year net PML for the Florida hurricane zone?",
    "How many risk objects have unconfirmed geocode status, and in which territories?",
    "Which peril zone has the highest total TIV concentration, and what is the net-to-gross PML ratio at the 1-in-250 year return period?",
]


# ── entry point ───────────────────────────────────────────────────────────────

def _check_model() -> None:
    available = [m.model for m in ollama.list().models]
    # accept "qwen2.5" when "qwen2.5:latest" is installed
    if not any(m == MODEL or m.startswith(MODEL + ":") for m in available):
        log.error("Model '%s' not installed. Available: %s", MODEL, available)
        log.error("Run:  ollama pull %s", MODEL)
        sys.exit(1)


def _load_graph() -> Graph:
    if not TTL_IN.exists():
        log.error("Context graph not found: %s", TTL_IN)
        log.error("Run:  make build-cat  (or python insurance/cat-exposure/03-context-graph/build_graph.py)")
        sys.exit(1)
    g = Graph()
    g.parse(str(TTL_IN), format="turtle")
    log.info("Loaded context graph: %d triples", len(g))
    return g


if __name__ == "__main__":
    _check_model()
    graph = _load_graph()

    questions = sys.argv[1:] if len(sys.argv) > 1 else DEMO_QUESTIONS
    for q in questions:
        print(f"\n{'─' * 70}")
        print(f"Q: {q}")
        print(f"{'─' * 70}")
        answer = ask(q, graph)
        print(f"A: {answer}")
