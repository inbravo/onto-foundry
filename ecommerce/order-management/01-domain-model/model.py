"""
E-commerce domain model: the nine tables of an online store.

Description:
    One dataclass per table, matching the columns of the Parquet files in data/.
    TABLES records each table's description, keys and foreign keys.
    connect() exposes the files as read-only DuckDB views, so the data is
    queried where it is and never copied into the context graph.

Usage:
    python ecommerce/order-management/01-domain-model/model.py

Call flow:
    connect()
      -> one view per table over data/<table>.parquet
      -> external file access limited to data/
    check_keys()
      -> primary keys unique, foreign keys resolve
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
from dataclasses import dataclass, fields
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "_shared"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.ecommerce.model")

import duckdb  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent / "data"


# ── entities ──────────────────────────────────────────────────────────────────

@dataclass
class Customer:
    user_id: str
    first_name: str
    last_name: str
    email: str
    address1: str
    address2: str
    city: str
    state: str
    zip: str
    country: str


@dataclass
class Order:
    order_id: str
    user_id: str
    status: str
    ship_address1: str
    ship_address2: str
    ship_city: str
    ship_state: str
    ship_zip: str
    ship_country: str


@dataclass
class OrderItem:
    order_id: str
    line_number: int
    item_id: str
    product_id: str
    price: float             # price paid for this line


@dataclass
class Product:
    product_id: str
    name: str


@dataclass
class ProductVariant:
    item_id: str
    product_id: str
    price: float             # current list price
    available: bool


@dataclass
class VariantOption:
    item_id: str
    option_name: str
    option_value: str


@dataclass
class PaymentMethod:
    payment_method_id: str
    user_id: str
    source: str
    brand: str
    last_four: str
    gift_card_balance: float


@dataclass
class Payment:
    order_id: str
    payment_number: int
    transaction_type: str    # payment | refund
    amount: float
    payment_method_id: str


@dataclass
class Shipment:
    tracking_id: str
    order_id: str


# ── table registry ────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Table:
    name: str
    entity: type
    description: str                              # from the AWS Glue catalog
    key: tuple[str, ...]
    foreign_keys: tuple[tuple[str, str], ...] = ()   # (column, "table.column")

    @property
    def columns(self) -> list[str]:
        return [f.name for f in fields(self.entity)]


TABLES: tuple[Table, ...] = (
    Table("customers", Customer,
          "Store accounts with contact details and home address.",
          ("user_id",)),
    Table("orders", Order,
          "Customer orders with status and shipping address.",
          ("order_id",),
          (("user_id", "customers.user_id"),)),
    Table("order_items", OrderItem,
          "The variants in each order and the price paid.",
          ("order_id", "line_number"),
          (("order_id", "orders.order_id"),
           ("item_id", "product_variants.item_id"),
           ("product_id", "products.product_id"))),
    Table("products", Product,
          "The store's product types.",
          ("product_id",)),
    Table("product_variants", ProductVariant,
          "Purchasable variants of each product, with price.",
          ("item_id",),
          (("product_id", "products.product_id"),)),
    Table("variant_options", VariantOption,
          "The option values that define each variant.",
          ("item_id", "option_name"),
          (("item_id", "product_variants.item_id"),)),
    Table("payment_methods", PaymentMethod,
          "Payment methods saved on each store account.",
          ("payment_method_id",),
          (("user_id", "customers.user_id"),)),
    Table("payments", Payment,
          "Charges and refunds on each order.",
          ("order_id", "payment_number"),
          (("order_id", "orders.order_id"),
           ("payment_method_id", "payment_methods.payment_method_id"))),
    Table("shipments", Shipment,
          "Tracking numbers of shipped orders.",
          ("tracking_id", "order_id"),
          (("order_id", "orders.order_id"),)),
)


# ── source connection ─────────────────────────────────────────────────────────

def connect() -> duckdb.DuckDBPyConnection:
    """
    Open DuckDB with one view per table over the Parquet files.

    File access is limited to the data folder and then locked, so SQL written
    by a language model cannot read or write anything else.

    Returns:
        duckdb.DuckDBPyConnection: connection ready for SELECT queries
    Raises:
        FileNotFoundError: a table's Parquet file is missing
    """
    missing = [t.name for t in TABLES if not (DATA_DIR / f"{t.name}.parquet").exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing Parquet files in {DATA_DIR}: {', '.join(missing)}. See README.md, 'Get the data'."
        )

    con = duckdb.connect()
    for t in TABLES:
        path = str(DATA_DIR / f"{t.name}.parquet").replace("'", "''")
        con.execute(f"CREATE VIEW {t.name} AS SELECT * FROM read_parquet('{path}')")

    data_dir = str(DATA_DIR).replace("'", "''")
    con.execute(f"SET allowed_directories=['{data_dir}']")
    con.execute("SET enable_external_access=false")
    con.execute("SET lock_configuration=true")
    return con


# ── checks ────────────────────────────────────────────────────────────────────

def check_keys(con: duckdb.DuckDBPyConnection) -> list[str]:
    """
    Check that columns match the dataclasses, keys are unique and links resolve.

    Args:
        con: connection from connect()
    Returns:
        list[str]: one message per problem; empty when the data is sound
    """
    problems: list[str] = []
    for t in TABLES:
        actual = [row[0] for row in con.execute(f"DESCRIBE {t.name}").fetchall()]
        if actual != t.columns:
            problems.append(f"{t.name}: columns {actual} differ from the dataclass {t.columns}")
            continue

        key = ", ".join(t.key)
        dupes = con.execute(
            f"SELECT COUNT(*) FROM (SELECT {key} FROM {t.name} GROUP BY {key} HAVING COUNT(*) > 1)"
        ).fetchone()[0]
        if dupes:
            problems.append(f"{t.name}: {dupes} duplicate values of ({key})")

        for column, target in t.foreign_keys:
            parent, parent_column = target.split(".")
            orphans = con.execute(
                f"SELECT COUNT(*) FROM {t.name} c WHERE NOT EXISTS "
                f"(SELECT 1 FROM {parent} p WHERE p.{parent_column} = c.{column})"
            ).fetchone()[0]
            if orphans:
                problems.append(f"{t.name}.{column}: {orphans} rows with no match in {target}")
    return problems


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    con = connect()
    for t in TABLES:
        rows = con.execute(f"SELECT COUNT(*) FROM {t.name}").fetchone()[0]
        log.info("%-17s %5d rows  %2d columns", t.name, rows, len(t.columns))
    problems = check_keys(con)
    for p in problems:
        log.warning(p)
    log.info("Key and link checks: %s", "FAILED" if problems else "all passed")
    sys.exit(1 if problems else 0)
