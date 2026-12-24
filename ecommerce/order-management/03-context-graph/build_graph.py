"""
Build the e-commerce context graph: the ontology plus metadata about the tables.

Description:
    The graph holds tables, columns, joins, a few category values and the links
    from each table and column to the ontology. It holds no rows; the data stays
    in the Parquet files and is queried with SQL.

Usage:
    python ecommerce/order-management/03-context-graph/build_graph.py

Call flow:
    build(con)
      -> load 02-ontology/online_store.ttl
      -> add one ctx:Table per table and one ctx:Column per column
      -> link them to ontology classes and properties
    validate(g)        SHACL: every table and column described and linked
    check_values(g)    the values in the data are the ones the ontology allows
    serialise to store-context.ttl
"""
# ─────────────────────────────────────────────────────
# Author   : Amit Dixit
# GitHub   : https://github.com/inbravo
# Web      : https://inbravo.github.io
# LinkedIn : https://www.linkedin.com/in/inbravo/
# ─────────────────────────────────────────────────────
from __future__ import annotations

import logging
import sys
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parents[1]
ROOT    = EXAMPLE.parents[1]
TTL_IN  = EXAMPLE / "02-ontology" / "online_store.ttl"
SHAPES  = EXAMPLE / "03-context-graph" / "metadata_shapes.ttl"
TTL_OUT = EXAMPLE / "03-context-graph" / "store-context.ttl"

sys.path.insert(0, str(ROOT / "_shared"))
sys.path.insert(0, str(EXAMPLE / "01-domain-model"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.ecommerce.build_graph")

from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef  # noqa: E402
from rdflib.collection import Collection  # noqa: E402
from model import TABLES, connect  # noqa: E402

EC  = Namespace("http://ontology-foundry.io/ecommerce#")
CTX = Namespace("http://ontology-foundry.io/ecommerce/context#")
SH  = Namespace("http://www.w3.org/ns/shacl#")


# ── links from tables and columns to the ontology ─────────────────────────────

TABLE_CLASS: dict[str, URIRef] = {
    "customers":        EC.Customer,
    "orders":           EC.Order,
    "order_items":      EC.OrderItem,
    "products":         EC.Product,
    "product_variants": EC.ProductVariant,
    "variant_options":  EC.VariantOption,
    "payment_methods":  EC.PaymentMethod,
    "payments":         EC.Payment,
    "shipments":        EC.Shipment,
}

COLUMN_PROPERTY: dict[str, dict[str, URIRef]] = {
    "customers": {
        "user_id": EC.customerId, "first_name": EC.firstName, "last_name": EC.lastName,
        "email": EC.email, "address1": EC.homeStreet1, "address2": EC.homeStreet2,
        "city": EC.homeCity, "state": EC.homeState, "zip": EC.homeZip, "country": EC.homeCountry,
    },
    "orders": {
        "order_id": EC.orderId, "user_id": EC.placedBy, "status": EC.orderStatus,
        "ship_address1": EC.shipStreet1, "ship_address2": EC.shipStreet2, "ship_city": EC.shipCity,
        "ship_state": EC.shipState, "ship_zip": EC.shipZip, "ship_country": EC.shipCountry,
    },
    "order_items": {
        "order_id": EC.inOrder, "line_number": EC.lineNumber, "item_id": EC.forVariant,
        "product_id": EC.forProduct, "price": EC.pricePaid,
    },
    "products": {"product_id": EC.productId, "name": EC.productName},
    "product_variants": {
        "item_id": EC.variantId, "product_id": EC.variantOf,
        "price": EC.currentPrice, "available": EC.isAvailable,
    },
    "variant_options": {
        "item_id": EC.optionOfVariant, "option_name": EC.optionName, "option_value": EC.optionValue,
    },
    "payment_methods": {
        "payment_method_id": EC.paymentMethodId, "user_id": EC.savedBy, "source": EC.paymentSource,
        "brand": EC.cardBrand, "last_four": EC.lastFourDigits, "gift_card_balance": EC.giftCardBalance,
    },
    "payments": {
        "order_id": EC.paymentForOrder, "payment_number": EC.paymentNumber,
        "transaction_type": EC.transactionType, "amount": EC.paymentAmount,
        "payment_method_id": EC.paidWith,
    },
    "shipments": {"tracking_id": EC.trackingNumber, "order_id": EC.shipmentOfOrder},
}

# Category columns whose distinct values go into the graph, so SQL filters use
# the right spelling. Never add a column that holds personal data.
PROFILED_COLUMNS: tuple[tuple[str, str], ...] = (
    ("orders", "status"),
    ("payments", "transaction_type"),
    ("payment_methods", "source"),
    ("variant_options", "option_name"),
)


def column_node(table: str, column: str) -> URIRef:
    return CTX[f"{table}.{column}"]


# ── build ─────────────────────────────────────────────────────────────────────

def build(con) -> Graph:
    """
    Load the ontology and add the table metadata.

    Args:
        con: DuckDB connection from model.connect()
    Returns:
        Graph: ontology and metadata; no rows
    """
    g = Graph()
    g.parse(str(TTL_IN), format="turtle")
    g.bind("ec", EC)
    g.bind("ctx", CTX)
    log.info("Loaded ontology: %d triples from %s", len(g), TTL_IN.name)

    for t in TABLES:
        table = CTX[t.name]
        g.add((table, RDF.type, CTX.Table))
        g.add((table, RDFS.label, Literal(t.name)))
        g.add((table, RDFS.comment, Literal(t.description)))
        g.add((table, CTX.mappedTo, TABLE_CLASS[t.name]))

        for position, row in enumerate(con.execute(f"DESCRIBE {t.name}").fetchall()):
            name, data_type = row[0], row[1]
            column = column_node(t.name, name)
            g.add((table, CTX.hasColumn, column))
            g.add((column, RDF.type, CTX.Column))
            g.add((column, RDFS.label, Literal(name)))
            g.add((column, CTX.dataType, Literal(data_type)))
            g.add((column, CTX.position, Literal(position)))
            if name in COLUMN_PROPERTY[t.name]:
                g.add((column, CTX.mappedTo, COLUMN_PROPERTY[t.name][name]))

        for name, target in t.foreign_keys:
            parent, parent_column = target.split(".")
            g.add((column_node(t.name, name), CTX.joinsTo, column_node(parent, parent_column)))

    for table, column in PROFILED_COLUMNS:
        for (value,) in con.execute(f"SELECT DISTINCT {column} FROM {table} ORDER BY 1").fetchall():
            g.add((column_node(table, column), CTX.observedValue, Literal(value)))

    log.info("Added metadata for %d tables. Total triples: %d", len(TABLES), len(g))
    return g


# ── checks ────────────────────────────────────────────────────────────────────

def validate(g: Graph) -> bool:
    """
    SHACL check that every table and column is described and linked.

    Args:
        g: the context graph
    Returns:
        bool: True if valid, or if pyshacl is not installed
    """
    try:
        import pyshacl
    except ImportError:
        log.warning("pyshacl not installed — skipping SHACL validation")
        return True

    valid, _, report = pyshacl.validate(g, shacl_graph=Graph().parse(str(SHAPES), format="turtle"))
    if valid:
        log.info("SHACL: every table and column is described and linked")
    else:
        for line in report.splitlines():
            if line.strip():
                log.warning("  %s", line)
    return valid


def check_values(g: Graph) -> bool:
    """
    Check that profiled values are among those the ontology allows (sh:in).

    Args:
        g: the context graph
    Returns:
        bool: True when no unexpected value is found
    """
    ok = True
    allowed_by_property: dict = {}
    for constraint, allowed in g.subject_objects(SH["in"]):
        path = g.value(constraint, SH.path)
        allowed_by_property[path] = {str(v) for v in Collection(g, allowed)}

    for column in g.subjects(RDF.type, CTX.Column):
        allowed = allowed_by_property.get(g.value(column, CTX.mappedTo))
        if allowed is None:
            continue
        unexpected = {str(v) for v in g.objects(column, CTX.observedValue)} - allowed
        if unexpected:
            ok = False
            log.warning("%s has values the ontology does not list: %s",
                        column.split("#")[-1], sorted(unexpected))
    if ok:
        log.info("Values in the data match the ontology's allowed values")
    return ok


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    g = build(connect())
    passed = all([validate(g), check_values(g)])
    g.serialize(str(TTL_OUT), format="turtle")
    log.info("Serialised context graph → %s", TTL_OUT.relative_to(ROOT))
    sys.exit(0 if passed else 1)
