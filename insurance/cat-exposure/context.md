# Cat Exposure Vertical — Context

## Domain

Catastrophe (cat) exposure management for a P&C insurer: TIV accumulation by peril zone, geocode quality guardrail, and PML lookup from an external cat model.

## Benchmark question

> What is our total net insured value for hurricane peril in Florida for Q4 2026, and what is the 1-in-250-year PML?

## Entities (Wave 1 MVO)

| Entity | Key attributes |
|--------|---------------|
| `RiskObject` | lat, lon, construction, occupancy, replacementValue, TIV, geocodeStatus |
| `PerilZone` | territory (string label), peril |
| `CatModelKPI` | returnPeriod, pmlGross, pmlNet (pre-seeded, read-only) |
| `CatXLTreaty` | retention, limit, cessionRate (Florida hurricane, two layers) |

## Design decisions

**Territory labels (not H3).** Wave 1 uses string labels ("FL", "CA", "TX") to keep the graph dependency-free. Wave 2 upgrade path: replace `cat:zoneTerritory` with H3 resolution-5 hexagonal index via Apache Sedona / Databricks.

**PML as read-only KPI.** PML at 1-in-100/250/500yr is output from an external cat model (RMS Miu or AIR Touchstone). It is bound as a pre-seeded triple — the ontology never attempts to compute it. Gross PML is before reinsurance; net PML is after the two-layer Florida hurricane XL tower.

**Geocode SHACL guardrail.** `cat:geocodeStatus sh:in (cat:GS_Confirmed cat:GS_Rooftop cat:GS_Parcel)` — any `RiskObject` with `cat:GS_Unconfirmed` triggers a SHACL violation. The seed data includes three deliberately unconfirmed objects to demonstrate the guardrail.

**Separation from insurance/.** This is a separate top-level vertical, not a sub-wave of `insurance/`. The domain model, ontology namespace, and agent questions are distinct.

## Seed portfolio

- 25 risk objects: 15 FL hurricane, 6 CA earthquake, 4 TX windstorm
- 3 deliberately UNCONFIRMED geocodes (2 FL, 1 CA) — trigger SHACL violations
- 9 CatModelKPIs: 3 zones × 3 return periods (100yr, 250yr, 500yr)
- 2 CatXL treaty layers: Florida hurricane only (CA and TX unprotected in this portfolio)

## Wave 2 upgrade paths

- Replace territory string labels with H3 resolution-5 hexagonal index
- Add `Policy` and `Coverage` entities for policy-level exposure drill-down
- Integrate live RMS/AIR API calls to refresh PML values on demand
- Add `SurgeMultiplier` KPI entity for post-event demand-surge adjustments

## Stack

- `rdflib` — OWL/Turtle authoring and SPARQL
- `pyshacl` — SHACL validation (optional; install via `pip install pyshacl`)
- `ollama` — local LLM tool-call agent (Qwen2.5)

## Run

```bash
make build-cat   # builds cat-context.ttl
make run-cat     # runs the agent with demo questions
```
