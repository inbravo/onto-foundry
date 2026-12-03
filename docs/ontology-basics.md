# Ontology Basics — OWL 2, SKOS, and SHACL

Each vertical in this repo expresses its domain knowledge in a single `.ttl` file that combines three W3C standards. This document explains what each standard does and how they work together, using the insurance ontology as a running example.

---

## The three layers

```
OWL 2    →  the schema      — what things ARE (classes, properties, relationships)
SKOS     →  the vocabulary  — what things MEAN (labels, definitions, enumerations)
SHACL    →  the validation  — what data MUST look like (constraints on instances)
```

All three live in one `.ttl` file. `rdflib` loads all three at once; `pyshacl` validates data against the SHACL shapes; SPARQL queries traverse OWL structure and SKOS labels.

---

## OWL 2 — the schema

OWL 2 (Web Ontology Language) lets you formally declare classes, properties, and relationships. A reasoner (HermiT, Pellet) can then infer new facts from these declarations.

### Classes

A class defines a type of thing.

```turtle
ins:Policy a owl:Class ;
    rdfs:label "Policy" ;
    skos:definition "A contract of insurance between an insurer and an insured." .

ins:Claim a owl:Class ;
    rdfs:label "Claim" ;
    skos:definition "A formal request for payment under a policy." .
```

### Object properties

An object property links two *instances* (thing → thing).

```turtle
ins:coveredBy a owl:ObjectProperty ;
    rdfs:domain ins:Claim ;    # subject must be a Claim
    rdfs:range  ins:Policy ;   # object must be a Policy
    rdfs:label "coveredBy" .
```

### Datatype properties

A datatype property links an instance to a *literal value* (thing → number/string/date).

```turtle
ins:earnedPremium a owl:DatatypeProperty ;
    rdfs:domain ins:Policy ;
    rdfs:range  xsd:decimal .

ins:ratioValue a owl:DatatypeProperty ;
    rdfs:domain ins:LossRatioRecord ;
    rdfs:range  xsd:decimal .
```

### Quick reference

| Concept | Purpose | Example |
|---|---|---|
| `owl:Class` | Declare a type | `ins:Policy`, `ins:Claim` |
| `owl:ObjectProperty` | Link two instances | `ins:coveredBy` (Claim → Policy) |
| `owl:DatatypeProperty` | Link instance to literal | `ins:ratioValue` (Record → decimal) |
| `rdfs:domain` | Subject must be of this class | `ins:hasInsured` domain = Policy |
| `rdfs:range` | Object must be of this class/type | `ins:hasInsured` range = Party |
| `rdfs:label` | Human-readable name | `"Policy"` |

---

## SKOS — the vocabulary

SKOS (Simple Knowledge Organization System) adds human-readable meaning and controlled vocabularies. It does not change the logical structure — it annotates it.

### Definitions on classes

```turtle
ins:Party a owl:Class ;
    skos:definition "Any legal or natural person in an insurance contract." .
```

### Concept schemes — enumerations

SKOS is used here to define the allowed values for `LineOfBusiness` and `LossRatioVariant`. Each value is an *instance* of its class, labelled and defined with SKOS.

```turtle
ins:LoB_Marine a ins:LineOfBusiness ;
    skos:prefLabel "Marine" .

ins:LRV_Incurred a ins:LossRatioVariant ;
    skos:prefLabel "Incurred" ;
    skos:definition "(Paid + case reserve) ÷ earned premium." .

ins:LRV_Ultimate a ins:LossRatioVariant ;
    skos:prefLabel "Ultimate" ;
    skos:definition "(Incurred + IBNR) ÷ earned premium." .
```

### Cross-ontology alignment

`skos:exactMatch` links your ontology's terms to external standards without merging the ontologies.

```turtle
# Example: banking vertical linking to FIBO
mdrm:RCON2200 skos:exactMatch fibo:DomesticDepositLiability .
```

### Quick reference

| Concept | Purpose | Example |
|---|---|---|
| `skos:prefLabel` | Canonical display label | `"Marine"`, `"Incurred"` |
| `skos:definition` | Human-readable meaning | Explains what Incurred LR means |
| `skos:altLabel` | Synonym / alternative label | `"Paid + Reserve LR"` |
| `skos:broader` | Parent concept | `LRV_Ultimate` broader than `LRV_Incurred` |
| `skos:narrower` | Child concept | Inverse of `skos:broader` |
| `skos:exactMatch` | Cross-ontology alignment | Your term ↔ FIBO term |

> **Why SKOS matters for agents:** The system prompt fed to the LLM includes `skos:definition` text. This is how the agent knows what `ins:LRV_Incurred` *means* conceptually, not just that it *exists* as a URI. Good SKOS definitions are the difference between a sharp agent and a confused one.

---

## SHACL — the validation

SHACL (Shapes Constraint Language) defines rules that *data instances* must satisfy. It runs against the context graph (Step 3 — `03-context-graph/`), not against the schema itself.

### A node shape

```turtle
ins:PolicyShape a sh:NodeShape ;
    sh:targetClass ins:Policy ;        # applies to every instance of ins:Policy

    sh:property [
        sh:path    ins:earnedPremium ;
        sh:minCount 1 ;                # must appear at least once
        sh:datatype xsd:decimal        # must be a decimal
    ] ;

    sh:property [
        sh:path    ins:hasLoBusiness ;
        sh:minCount 1                  # every Policy must have a line of business
    ] .
```

If `build_graph.py` creates a `Policy` without `earnedPremium`, running `pyshacl` against the graph produces a constraint violation — the same concept as a SQL `NOT NULL` constraint, but for graphs.

### Running SHACL validation

```bash
# Validate the context graph against the ontology's SHACL shapes
.venv/bin/python -c "
import pyshacl
from rdflib import Graph

data  = Graph().parse('insurance/loss-ratio/03-context-graph/insurance-context.ttl')
shacl = Graph().parse('insurance/loss-ratio/02-ontology/insurance.ttl')

r = pyshacl.validate(data, shacl_graph=shacl, inference='rdfs')
print('Valid:', r[0])
print(r[2])
"
```

### Quick reference

| Concept | Purpose |
|---|---|
| `sh:NodeShape` | A rule that applies to a class |
| `sh:targetClass` | Which class the shape validates |
| `sh:path` | Which property is being constrained |
| `sh:minCount 1` | Property must appear at least once |
| `sh:maxCount` | Property must appear at most N times |
| `sh:datatype` | Value must be this XSD type |
| `sh:in` | Value must be from an enumerated list |
| `sh:pattern` | Value must match a regex |
| `sh:minInclusive` | Numeric lower bound |

---

## How they fit together

```
Step 2 — ontology.ttl
├── OWL 2 classes and properties    →  the schema (what exists)
├── SKOS labels and definitions      →  the vocabulary (what it means)
└── SHACL shapes                     →  the contract (what data must satisfy)

Step 3 — build_graph.py
└── Populates instances into rdflib
    └── pyshacl validates against Step 2 SHACL shapes

Step 4 — agent.py
└── LLM receives OWL schema + SKOS definitions in its system prompt
    └── Writes SPARQL using the OWL class/property URIs
        └── rdflib executes SPARQL against the Step 3 context graph
```

---

## Turtle syntax primer

All ontology files in this repo are written in Turtle (`.ttl`), one of several RDF serialisation formats. Key syntax:

```turtle
# Prefix declarations — shorthand for full URIs
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix ins:  <http://ontology-foundry.io/insurance#> .

# A triple: subject  predicate  object .
ins:Policy  a  owl:Class .
#  ↑ subject   ↑ predicate (shorthand for rdf:type)   ↑ object

# Semicolon — same subject, new predicate
ins:Policy a owl:Class ;
    rdfs:label "Policy" ;          # string literal
    skos:definition "..." .        # last triple ends with full stop

# Square brackets — blank node (anonymous instance)
sh:property [ sh:path ins:earnedPremium ; sh:minCount 1 ] .
```

---

## Further reading

- [OWL 2 Primer (W3C)](https://www.w3.org/TR/owl2-primer/)
- [SKOS Reference (W3C)](https://www.w3.org/TR/skos-reference/)
- [SHACL Specification (W3C)](https://www.w3.org/TR/shacl/)
- [RDF Turtle Syntax (W3C)](https://www.w3.org/TR/turtle/)
- [Protégé Desktop](https://protege.stanford.edu) — open-source OWL editor; load any `.ttl` file from this repo
- [FIBO](https://spec.edmcouncil.org/fibo/) — Financial Industry Business Ontology; relevant for the banking vertical
