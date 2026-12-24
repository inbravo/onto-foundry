"""
Turn the context graph into the text a language model reads before writing SQL.

Description:
    render(g, with_ontology=False) gives only what a data catalog knows:
    tables, columns, types, joins and category values.
    render(g, with_ontology=True) adds the business meaning from the ontology:
    definitions, terms with their rules, and measures.

Usage:
    python ecommerce/order-management/04-agent-query/context.py

Call flow:
    render(g, with_ontology)
      -> SPARQL for tables and columns
      -> (ontology) _meaning() per table and column
      -> (ontology) _terms()    rules from SHACL, written with column names
      -> (ontology) _measures() SKOS concepts and the columns they use
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

from pathlib import Path

from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import SKOS

EXAMPLE   = Path(__file__).resolve().parents[1]
GRAPH_TTL = EXAMPLE / "03-context-graph" / "store-context.ttl"

EC  = Namespace("http://ontology-foundry.io/ecommerce#")
CTX = Namespace("http://ontology-foundry.io/ecommerce/context#")
SH  = Namespace("http://www.w3.org/ns/shacl#")

COLUMNS_QUERY = """
SELECT ?tableName ?comment ?column ?columnName ?type WHERE {
    ?table a ctx:Table ; rdfs:label ?tableName ; rdfs:comment ?comment ; ctx:hasColumn ?column .
    ?column rdfs:label ?columnName ; ctx:dataType ?type ; ctx:position ?position .
}
ORDER BY ?tableName ?position
"""


# ── helpers ───────────────────────────────────────────────────────────────────

def _short(node: URIRef) -> str:
    """'…/context#orders.status' -> 'orders.status'."""
    return str(node).split("#")[-1]


def _column_for(g: Graph, prop: URIRef) -> str | None:
    """The table.column mapped to an ontology property, if any."""
    for column in g.subjects(CTX.mappedTo, prop):
        return _short(column)
    return None


def _table_for(g: Graph, cls: URIRef) -> str | None:
    for table in g.subjects(CTX.mappedTo, cls):
        return _short(table)
    return None


def _meaning(g: Graph, node: URIRef) -> str:
    """Label, other names and definition of the term a table or column maps to."""
    term = g.value(node, CTX.mappedTo)
    definition = g.value(term, SKOS.definition) if term else None
    if not definition:
        return ""
    others = sorted(str(a) for a in g.objects(term, SKOS.altLabel))
    also = f" (also called {', '.join(others)})" if others else ""
    return f"{g.value(term, RDFS.label)}{also}: {definition}"


def _literal(value) -> str:
    python = value.toPython()
    if isinstance(python, bool):
        return "true" if python else "false"
    return f"'{python}'"


def _rule(g: Graph, shape: URIRef) -> str:
    """Write a SHACL shape's conditions using column names."""
    conditions = []
    for constraint in g.objects(shape, SH.property):
        path = g.value(constraint, SH.path)
        inverse = g.value(path, SH.inversePath)
        value = g.value(constraint, SH.hasValue)
        if inverse is not None and g.value(constraint, SH.minCount) is not None:
            table, column = _column_for(g, inverse).split(".")
            target = g.value(CTX[f"{table}.{column}"], CTX.joinsTo)
            conditions.append(f"at least one row in {table} where {table}.{column} = {_short(target)}")
        elif value is not None:
            conditions.append(f"{_column_for(g, path)} = {_literal(value)}")
    return " and ".join(conditions)


def _terms(g: Graph) -> list[str]:
    lines = []
    for shape in sorted(g.subjects(RDF.type, SH.NodeShape), key=str):
        term = g.value(shape, SH.targetClass)
        parent = g.value(term, RDFS.subClassOf)
        rule = _rule(g, shape)
        if parent is None or not rule:
            continue
        others = sorted(str(a) for a in g.objects(term, SKOS.altLabel))
        also = f" (also called {', '.join(others)})" if others else ""
        lines.append(
            f"- {g.value(term, RDFS.label)}{also}: {g.value(term, SKOS.definition)} "
            f"Table {_table_for(g, parent)}. Rule: {rule}."
        )
    return lines


def _measures(g: Graph) -> list[str]:
    lines = []
    for concept in sorted(g.subjects(RDF.type, SKOS.Concept), key=str):
        columns = sorted(filter(None, (_column_for(g, p) for p in g.objects(concept, EC.computedFrom))))
        lines.append(
            f"- {g.value(concept, SKOS.prefLabel)}: {g.value(concept, SKOS.definition)} "
            f"Columns: {', '.join(columns)}."
        )
    return lines


# ── render ────────────────────────────────────────────────────────────────────

def render(g: Graph, with_ontology: bool = True) -> str:
    """
    Describe the database for the model.

    Args:
        g: the context graph
        with_ontology: include business meaning, terms and measures
    Returns:
        str: plain-text context
    """
    lines = ["## Tables"]
    current = None
    for row in g.query(COLUMNS_QUERY, initNs={"ctx": CTX, "rdfs": RDFS}):
        name = str(row.tableName)
        if name != current:
            current = name
            lines.append(f"\n{name}: {row.comment}")
            if with_ontology:
                lines.append(f"  means {_meaning(g, CTX[name])}")

        text = f"  - {row.columnName} {row.type}"
        target = g.value(row.column, CTX.joinsTo)
        if target is not None:
            text += f", joins {_short(target)}"
        values = sorted(str(v) for v in g.objects(row.column, CTX.observedValue))
        if values:
            text += f", values: {', '.join(values)}"
        if with_ontology:
            meaning = _meaning(g, row.column)
            if meaning:
                text += f". {meaning}"
        lines.append(text)

    if with_ontology:
        lines += ["\n## Business terms"] + _terms(g)
        lines += ["\n## Business measures"] + _measures(g)
    return "\n".join(lines)


def load_graph() -> Graph:
    if not GRAPH_TTL.exists():
        raise FileNotFoundError(f"{GRAPH_TTL} not found. Run 03-context-graph/build_graph.py first.")
    return Graph().parse(str(GRAPH_TTL), format="turtle")


if __name__ == "__main__":
    print(render(load_graph()))
