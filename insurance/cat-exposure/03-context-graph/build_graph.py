"""
Build the cat-exposure context graph: loads the OWL schema, populates it with
seed data from the domain model, runs optional SHACL validation, and serialises
the result to cat-context.ttl.

Usage:
    python cat-exposure/03-context-graph/build_graph.py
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
from decimal import Decimal

ROOT    = Path(__file__).resolve().parents[3]
TTL_IN  = ROOT / "insurance" / "cat-exposure" / "02-ontology" / "catastrophe.ttl"
TTL_OUT = ROOT / "insurance" / "cat-exposure" / "03-context-graph" / "cat-context.ttl"

sys.path.insert(0, str(ROOT / "_shared"))
sys.path.insert(0, str(ROOT / "insurance" / "cat-exposure" / "01-domain-model"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.cat_exposure.build_graph")

from rdflib import Graph, Namespace, URIRef, Literal, RDF, RDFS, XSD  # noqa: E402
from model import (  # noqa: E402
    seed_data,
    Peril,
    ConstructionClass,
    OccupancyType,
    GeocodeStatus,
    ReturnPeriod,
)

CAT  = Namespace("http://ontology-foundry.io/cat-exposure#")
DATA = Namespace("http://ontology-foundry.io/cat-exposure/data#")


# ── enum → URI helpers ────────────────────────────────────────────────────────

_PERIL_URI: dict[Peril, URIRef] = {
    Peril.HURRICANE:  CAT.Peril_Hurricane,
    Peril.EARTHQUAKE: CAT.Peril_Earthquake,
    Peril.FLOOD:      CAT.Peril_Flood,
    Peril.WILDFIRE:   CAT.Peril_Wildfire,
    Peril.WINDSTORM:  CAT.Peril_Windstorm,
}

_CONSTRUCTION_URI: dict[ConstructionClass, URIRef] = {
    ConstructionClass.MASONRY_NON_DUCTILE: CAT.CC_MasonryNonDuctile,
    ConstructionClass.WOOD_FRAME:          CAT.CC_WoodFrame,
    ConstructionClass.STEEL_MOMENT_FRAME:  CAT.CC_SteelMomentFrame,
    ConstructionClass.RC_SHEAR_WALL:       CAT.CC_RCShearWall,
}

_OCCUPANCY_URI: dict[OccupancyType, URIRef] = {
    OccupancyType.RESIDENTIAL: CAT.OT_Residential,
    OccupancyType.COMMERCIAL:  CAT.OT_Commercial,
    OccupancyType.INDUSTRIAL:  CAT.OT_Industrial,
    OccupancyType.HOSPITALITY: CAT.OT_Hospitality,
}

_GEOCODE_URI: dict[GeocodeStatus, URIRef] = {
    GeocodeStatus.CONFIRMED:   CAT.GS_Confirmed,
    GeocodeStatus.ROOFTOP:     CAT.GS_Rooftop,
    GeocodeStatus.PARCEL:      CAT.GS_Parcel,
    GeocodeStatus.UNCONFIRMED: CAT.GS_Unconfirmed,
}

_RETURN_PERIOD_URI: dict[ReturnPeriod, URIRef] = {
    ReturnPeriod.RP_100YR: CAT.RP_100yr,
    ReturnPeriod.RP_250YR: CAT.RP_250yr,
    ReturnPeriod.RP_500YR: CAT.RP_500yr,
}


# ── build ──────────────────────────────────────────────────────────────────────

def build() -> Graph:
    """
    Load the OWL schema, then populate the graph with seed data.

    Returns:
        Graph: fully populated rdflib graph (schema + instances)
    """
    g = Graph()
    g.parse(str(TTL_IN), format="turtle")
    g.bind("cat",  CAT)
    g.bind("data", DATA)
    log.info("Loaded ontology: %d triples from %s", len(g), TTL_IN.name)

    risks, kpis, treaties = seed_data()

    # ── populate PerilZones ───────────────────────────────────────────────────
    zone_uris: dict[str, URIRef] = {}
    seen_zones: set[str] = set()
    for risk in risks:
        z = risk.zone
        if z.zone_id in seen_zones:
            continue
        seen_zones.add(z.zone_id)
        uri = DATA[z.zone_id]
        zone_uris[z.zone_id] = uri
        g.add((uri, RDF.type,         CAT.PerilZone))
        g.add((uri, CAT.zoneId,       Literal(z.zone_id,     datatype=XSD.string)))
        g.add((uri, CAT.zoneTerritory,Literal(z.territory,   datatype=XSD.string)))
        g.add((uri, CAT.zonePeril,    _PERIL_URI[z.peril]))
        if z.description:
            g.add((uri, RDFS.comment, Literal(z.description, datatype=XSD.string)))
    log.info("Added %d PerilZone instances", len(seen_zones))

    # ── populate RiskObjects ──────────────────────────────────────────────────
    for risk in risks:
        uri = DATA[risk.risk_id.replace("-", "_")]
        zone_uri = zone_uris[risk.zone.zone_id]
        g.add((uri, RDF.type,              CAT.RiskObject))
        g.add((uri, CAT.riskId,            Literal(risk.risk_id,                    datatype=XSD.string)))
        g.add((uri, CAT.lat,               Literal(str(risk.lat),                   datatype=XSD.decimal)))
        g.add((uri, CAT.lon,               Literal(str(risk.lon),                   datatype=XSD.decimal)))
        g.add((uri, CAT.constructionClass, _CONSTRUCTION_URI[risk.construction]))
        g.add((uri, CAT.occupancyType,     _OCCUPANCY_URI[risk.occupancy]))
        g.add((uri, CAT.replacementValue,  Literal(str(risk.replacement_value),     datatype=XSD.decimal)))
        g.add((uri, CAT.tiv,               Literal(str(risk.tiv),                   datatype=XSD.decimal)))
        g.add((uri, CAT.geocodeStatus,     _GEOCODE_URI[risk.geocode_status]))
        g.add((uri, CAT.inPerilZone,       zone_uri))
    log.info("Added %d RiskObject instances", len(risks))

    # ── populate CatModelKPIs ─────────────────────────────────────────────────
    for kpi in kpis:
        uri = DATA[kpi.kpi_id.replace("-", "_")]
        zone_uri = zone_uris[kpi.zone.zone_id]
        g.add((uri, RDF.type,          CAT.CatModelKPI))
        g.add((uri, CAT.kpiId,         Literal(kpi.kpi_id,            datatype=XSD.string)))
        g.add((uri, CAT.kpiForZone,    zone_uri))
        g.add((uri, CAT.returnPeriod,  _RETURN_PERIOD_URI[kpi.return_period]))
        g.add((uri, CAT.pmlGross,      Literal(str(kpi.pml_gross),    datatype=XSD.decimal)))
        g.add((uri, CAT.pmlNet,        Literal(str(kpi.pml_net),      datatype=XSD.decimal)))
    log.info("Added %d CatModelKPI instances", len(kpis))

    # ── populate CatXLTreaties ────────────────────────────────────────────────
    for treaty in treaties:
        uri = DATA[treaty.treaty_id.replace("-", "_")]
        g.add((uri, RDF.type,              CAT.CatXLTreaty))
        g.add((uri, CAT.treatyId,          Literal(treaty.treaty_id,           datatype=XSD.string)))
        g.add((uri, CAT.treatyPeril,       _PERIL_URI[treaty.peril]))
        g.add((uri, CAT.treatyTerritory,   Literal(treaty.territory,           datatype=XSD.string)))
        g.add((uri, CAT.retention,         Literal(str(treaty.retention),      datatype=XSD.decimal)))
        g.add((uri, CAT.treatyLimit,       Literal(str(treaty.limit),          datatype=XSD.decimal)))
        g.add((uri, CAT.cessionRate,       Literal(str(treaty.cession_rate),   datatype=XSD.decimal)))
    log.info("Added %d CatXLTreaty instances", len(treaties))

    log.info("Total triples in graph: %d", len(g))
    return g


# ── validate ──────────────────────────────────────────────────────────────────

def validate(g: Graph) -> None:
    """
    Run SHACL validation and log results.
    Three unconfirmed geocodes in the seed data are expected to fail
    the geocodeStatus guardrail — this is intentional.

    Args:
        g: the populated context graph
    """
    try:
        import pyshacl
    except ImportError:
        log.warning("pyshacl not installed — skipping SHACL validation")
        return

    r = pyshacl.validate(g, shacl_graph=g, inference="rdfs", abort_on_first=False)
    valid, _, report_text = r
    if valid:
        log.info("SHACL: graph is valid")
    else:
        # expected: 3 violations for unconfirmed geocodes
        log.warning("SHACL: validation failed (expected — 3 unconfirmed geocodes in seed data)")
        for line in report_text.splitlines():
            if line.strip():
                log.warning("  %s", line)


# ── entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    g = build()
    validate(g)
    TTL_OUT.parent.mkdir(parents=True, exist_ok=True)
    g.serialize(str(TTL_OUT), format="turtle")
    log.info("Serialised context graph → %s", TTL_OUT.relative_to(ROOT))
