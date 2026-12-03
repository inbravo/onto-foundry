# Cat Exposure Vertical

Domain model → ontology → context graph → agent query, applied to **catastrophe exposure management**.

## What this vertical answers

> *"What is our total net insured value for hurricane peril in Florida, and what is the 1-in-250-year PML?"*

The agent combines TIV accumulation from risk objects with pre-seeded Probable Maximum Loss estimates from an external cat model (RMS Miu / AIR Touchstone), and applies a geocode quality guardrail before aggregating.

---

## Files

```
insurance/cat-exposure/
├── context.md                          # design decisions and Wave 2 upgrade paths
├── 01-domain-model/
│   └── model.py                        # dataclasses: RiskObject, PerilZone, CatModelKPI, CatXLTreaty
├── 02-ontology/
│   └── catastrophe.ttl                 # OWL 2 + SKOS + SHACL
├── 03-context-graph/
│   ├── build_graph.py                  # populates rdflib; runs SHACL validation
│   └── cat-context.ttl                 # generated — 613 triples
└── 04-agent-query/
    └── agent.py                        # Ollama qwen2.5 tool-call: NL → SPARQL → answer
```

---

## Domain model

| Entity | Key attributes | Notes |
|--------|---------------|-------|
| `RiskObject` | `lat`, `lon`, `construction`, `occupancy`, `replacementValue`, `tiv`, `geocodeStatus` | 25 synthetic objects across 3 territories |
| `PerilZone` | `zoneId`, `zonePeril`, `zoneTerritory` | FL Hurricane · CA Earthquake · TX Windstorm |
| `CatModelKPI` | `returnPeriod`, `pmlGross`, `pmlNet` | Pre-seeded from external model; read-only |
| `CatXLTreaty` | `retention`, `treatyLimit`, `cessionRate` | FL hurricane only; two XL layers |

### Seed portfolio summary

| Territory | Peril | Risk objects | Gross TIV (USD K) | Unconfirmed geocodes |
|-----------|-------|-------------|-------------------|---------------------|
| FL | Hurricane | 15 | 21,410 | 2 |
| CA | Earthquake | 6 | 11,320 | 1 |
| TX | Windstorm | 4 | 4,260 | 0 |

### Pre-seeded PML (USD thousands)

| Zone | 1-in-100 yr | 1-in-250 yr | 1-in-500 yr |
|------|------------|------------|------------|
| FL Hurricane | Gross 6,800 / Net 5,100 | Gross 12,400 / **Net 8,900** | Gross 19,500 / Net 13,200 |
| CA Earthquake | 3,200 / 3,200 | 6,800 / 6,800 | 11,500 / 11,500 |
| TX Windstorm | 850 / 850 | 1,600 / 1,600 | 2,800 / 2,800 |

Net PML for FL reflects the two-layer XL tower. CA and TX are unprotected in this portfolio.

---

## Ontology (catastrophe.ttl)

The `.ttl` file combines three W3C standards:

```
OWL 2    →  schema      — RiskObject, PerilZone, CatModelKPI, CatXLTreaty and their properties
SKOS     →  vocabulary  — Peril, ConstructionClass, OccupancyType, GeocodeStatus, ReturnPeriod enumerations
SHACL    →  validation  — geocode guardrail (key constraint), KPI and treaty shapes
```

### Geocode guardrail

The single most impactful SHACL constraint:

```turtle
cat:RiskObjectShape a sh:NodeShape ;
    sh:targetClass cat:RiskObject ;
    sh:property [
        sh:path    cat:geocodeStatus ;
        sh:in      ( cat:GS_Confirmed cat:GS_Rooftop cat:GS_Parcel ) ;
        sh:message "RiskObject geocode must be Confirmed, Rooftop, or Parcel ..."
    ] .
```

Three seed objects carry `cat:GS_Unconfirmed` to demonstrate the constraint. Running `build_graph.py` logs all three violations by risk ID and territory.

---

## Run

Requires Ollama running (`ollama serve`) with `qwen2.5` pulled.

```bash
# From the repo root
make build-cat   # builds cat-context.ttl; logs SHACL violations
make run-cat     # runs the agent with 4 demo questions
```

Or manually:

```bash
.venv/bin/python insurance/cat-exposure/03-context-graph/build_graph.py
.venv/bin/python insurance/cat-exposure/04-agent-query/agent.py
```

Custom question:

```bash
.venv/bin/python insurance/cat-exposure/04-agent-query/agent.py "What is total TIV for earthquake peril in California?"
```

---

## Demo questions and expected answers

| Question | Expected answer |
|----------|----------------|
| Total gross TIV for hurricane in Florida? | USD 21,410K |
| 1-in-250yr net PML for FL hurricane zone? | USD 8,900K |
| Risk objects with unconfirmed geocode? | 3 — RK-FL-014, RK-FL-015, RK-CA-006 |
| Highest TIV concentration zone? | FL Hurricane (USD 21,410K) |

---

## Design decisions

**Territory labels (not H3).** Wave 1 uses string labels ("FL", "CA", "TX") to keep dependencies minimal. Wave 2 upgrade: replace `cat:zoneTerritory` with H3 resolution-5 hexagonal index via Apache Sedona / Databricks.

**PML as read-only KPI.** Gross and net PML at 100yr / 250yr / 500yr are pre-seeded triples from an external cat model. The ontology never attempts to compute them.

**Separate vertical.** This is not a sub-wave of `insurance/`. The namespace (`http://ontology-foundry.io/cat-exposure#`), entity model, and agent questions are distinct.

---

## Wave 2 upgrade paths

- Replace territory string labels with H3 resolution-5 hexagonal index (Apache Sedona)
- Add `Policy` and `Coverage` entities for policy-level exposure drill-down
- Integrate live RMS/AIR API calls to refresh PML on demand
- Add `SurgeMultiplier` KPI entity for post-event demand-surge adjustments

---

→ [Root README](../../README.md) · [Ontology Basics](../../docs/ontology-basics.md) · [Loss-ratio example](../loss-ratio/)
