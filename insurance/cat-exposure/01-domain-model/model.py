"""
Catastrophe exposure domain model — core entities for TIV aggregation and PML reporting.
Covers: RiskObject, PerilZone, CatModelKPI, CatXLTreaty.

Usage:
    from model import seed_data, RiskObject, CatModelKPI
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
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_shared"))
import logging_config  # noqa: E402

logging_config.setup()
log = logging.getLogger("ontology.cat_exposure.model")


# ── enumerations ──────────────────────────────────────────────────────────────

class Peril(str, Enum):
    HURRICANE  = "Hurricane"
    EARTHQUAKE = "Earthquake"
    FLOOD      = "Flood"
    WILDFIRE   = "Wildfire"
    WINDSTORM  = "Windstorm"


class ConstructionClass(str, Enum):
    MASONRY_NON_DUCTILE = "MasonryNonDuctile"
    WOOD_FRAME          = "WoodFrame"
    STEEL_MOMENT_FRAME  = "SteelMomentFrame"
    RC_SHEAR_WALL       = "RCShearWall"


class OccupancyType(str, Enum):
    RESIDENTIAL = "Residential"
    COMMERCIAL  = "Commercial"
    INDUSTRIAL  = "Industrial"
    HOSPITALITY = "Hospitality"


class GeocodeStatus(str, Enum):
    CONFIRMED   = "Confirmed"    # address-level match, highest accuracy
    ROOFTOP     = "Rooftop"      # rooftop-level geocode, acceptable
    PARCEL      = "Parcel"       # parcel centroid, acceptable
    UNCONFIRMED = "Unconfirmed"  # unresolved — SHACL violation, blocks cat run


class ReturnPeriod(str, Enum):
    RP_100YR = "100yr"
    RP_250YR = "250yr"
    RP_500YR = "500yr"


# ── entities ──────────────────────────────────────────────────────────────────

@dataclass
class PerilZone:
    zone_id: str
    peril: Peril
    territory: str           # "FL", "CA", "TX"
    description: str = ""


@dataclass
class RiskObject:
    risk_id: str
    lat: float
    lon: float
    construction: ConstructionClass
    occupancy: OccupancyType
    replacement_value: Decimal   # USD thousands
    tiv: Decimal                 # Total Insured Value, USD thousands
    geocode_status: GeocodeStatus
    zone: PerilZone


@dataclass
class CatModelKPI:
    """
    Pre-seeded output from an external cat model (RMS Miu / AIR Touchstone).
    PML values are bound as read-only KPI triples — never recomputed in the ontology.
    """
    kpi_id: str
    zone: PerilZone
    return_period: ReturnPeriod
    pml_gross: Decimal   # USD thousands, before reinsurance
    pml_net: Decimal     # USD thousands, after cat XL recoveries


@dataclass
class CatXLTreaty:
    treaty_id: str
    peril: Peril
    territory: str
    retention: Decimal     # USD thousands — insurer retains losses below this
    limit: Decimal         # USD thousands — max treaty recovery within the layer
    cession_rate: Decimal  # fraction of layer ceded to reinsurer


# ── seed data ─────────────────────────────────────────────────────────────────

def seed_data() -> tuple[list[RiskObject], list[CatModelKPI], list[CatXLTreaty]]:
    """
    Returns a synthetic portfolio for three peril territories.
    Three risk objects are deliberately UNCONFIRMED to trigger SHACL violations.
    All monetary values are in USD thousands.

    Returns:
        tuple: (list[RiskObject], list[CatModelKPI], list[CatXLTreaty])
    """

    # ── peril zones ───────────────────────────────────────────────────────────
    zone_fl_hu  = PerilZone("Zone_FL_Hurricane",  Peril.HURRICANE,  "FL", "Florida Hurricane Zone")
    zone_ca_eq  = PerilZone("Zone_CA_Earthquake", Peril.EARTHQUAKE, "CA", "California Earthquake Zone")
    zone_tx_ws  = PerilZone("Zone_TX_Windstorm",  Peril.WINDSTORM,  "TX", "Texas Gulf Windstorm Zone")

    # ── risk objects: Florida hurricane (15) ──────────────────────────────────
    fl_risks = [
        RiskObject("RK-FL-001", 25.77, -80.19, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("450"),  Decimal("400"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-002", 25.76, -80.22, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("380"),  Decimal("350"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-003", 26.12, -80.14, ConstructionClass.MASONRY_NON_DUCTILE, OccupancyType.RESIDENTIAL,  Decimal("620"),  Decimal("580"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-004", 25.78, -80.18, ConstructionClass.STEEL_MOMENT_FRAME,  OccupancyType.COMMERCIAL,   Decimal("3200"), Decimal("3200"), GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-005", 26.11, -80.09, ConstructionClass.RC_SHEAR_WALL,       OccupancyType.COMMERCIAL,   Decimal("1800"), Decimal("1800"), GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-006", 28.54, -81.38, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("290"),  Decimal("270"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-007", 27.95, -82.46, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("510"),  Decimal("490"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-008", 25.79, -80.13, ConstructionClass.STEEL_MOMENT_FRAME,  OccupancyType.COMMERCIAL,   Decimal("4500"), Decimal("4500"), GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-009", 25.75, -80.25, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("340"),  Decimal("320"),  GeocodeStatus.ROOFTOP,     zone_fl_hu),
        RiskObject("RK-FL-010", 26.14, -80.11, ConstructionClass.RC_SHEAR_WALL,       OccupancyType.INDUSTRIAL,   Decimal("2100"), Decimal("2100"), GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-011", 25.80, -80.20, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("460"),  Decimal("440"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-012", 26.09, -80.15, ConstructionClass.MASONRY_NON_DUCTILE, OccupancyType.RESIDENTIAL,  Decimal("580"),  Decimal("560"),  GeocodeStatus.CONFIRMED,   zone_fl_hu),
        RiskObject("RK-FL-013", 25.81, -80.12, ConstructionClass.RC_SHEAR_WALL,       OccupancyType.HOSPITALITY,  Decimal("3600"), Decimal("3200"), GeocodeStatus.CONFIRMED,   zone_fl_hu),
        # deliberately UNCONFIRMED geocodes ↓ — these trigger SHACL violations
        RiskObject("RK-FL-014", 25.65, -80.30, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("420"),  Decimal("400"),  GeocodeStatus.UNCONFIRMED, zone_fl_hu),
        RiskObject("RK-FL-015", 26.15, -80.08, ConstructionClass.STEEL_MOMENT_FRAME,  OccupancyType.COMMERCIAL,   Decimal("2800"), Decimal("2800"), GeocodeStatus.UNCONFIRMED, zone_fl_hu),
    ]

    # ── risk objects: California earthquake (6) ───────────────────────────────
    ca_risks = [
        RiskObject("RK-CA-001", 34.05, -118.24, ConstructionClass.RC_SHEAR_WALL,      OccupancyType.RESIDENTIAL,  Decimal("850"),  Decimal("800"),  GeocodeStatus.CONFIRMED,   zone_ca_eq),
        RiskObject("RK-CA-002", 37.77, -122.42, ConstructionClass.STEEL_MOMENT_FRAME, OccupancyType.COMMERCIAL,   Decimal("4200"), Decimal("4200"), GeocodeStatus.CONFIRMED,   zone_ca_eq),
        RiskObject("RK-CA-003", 34.07, -118.26, ConstructionClass.WOOD_FRAME,         OccupancyType.RESIDENTIAL,  Decimal("720"),  Decimal("680"),  GeocodeStatus.CONFIRMED,   zone_ca_eq),
        RiskObject("RK-CA-004", 37.79, -122.40, ConstructionClass.STEEL_MOMENT_FRAME, OccupancyType.COMMERCIAL,   Decimal("3100"), Decimal("3100"), GeocodeStatus.CONFIRMED,   zone_ca_eq),
        RiskObject("RK-CA-005", 34.04, -118.22, ConstructionClass.MASONRY_NON_DUCTILE,OccupancyType.RESIDENTIAL,  Decimal("680"),  Decimal("640"),  GeocodeStatus.ROOFTOP,     zone_ca_eq),
        # deliberately UNCONFIRMED ↓
        RiskObject("RK-CA-006", 37.81, -122.38, ConstructionClass.RC_SHEAR_WALL,      OccupancyType.INDUSTRIAL,   Decimal("1900"), Decimal("1900"), GeocodeStatus.UNCONFIRMED, zone_ca_eq),
    ]

    # ── risk objects: Texas windstorm (4) ─────────────────────────────────────
    tx_risks = [
        RiskObject("RK-TX-001", 29.76, -95.37, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("320"),  Decimal("300"),  GeocodeStatus.CONFIRMED,   zone_tx_ws),
        RiskObject("RK-TX-002", 29.75, -95.36, ConstructionClass.STEEL_MOMENT_FRAME,  OccupancyType.COMMERCIAL,   Decimal("2200"), Decimal("2200"), GeocodeStatus.CONFIRMED,   zone_tx_ws),
        RiskObject("RK-TX-003", 30.27, -97.74, ConstructionClass.WOOD_FRAME,          OccupancyType.RESIDENTIAL,  Decimal("280"),  Decimal("260"),  GeocodeStatus.CONFIRMED,   zone_tx_ws),
        RiskObject("RK-TX-004", 29.77, -95.38, ConstructionClass.RC_SHEAR_WALL,       OccupancyType.INDUSTRIAL,   Decimal("1500"), Decimal("1500"), GeocodeStatus.CONFIRMED,   zone_tx_ws),
    ]

    all_risks = fl_risks + ca_risks + tx_risks

    # ── cat model KPIs (pre-seeded from external cat model) ───────────────────
    # Florida Hurricane — net PML reflects two-layer XL tower recovery
    # California Earthquake — no XL treaty in this portfolio; net = gross
    # Texas Windstorm — no XL treaty; net = gross
    kpis = [
        CatModelKPI("KPI-FL-HU-100",  zone_fl_hu, ReturnPeriod.RP_100YR, Decimal("6800"),  Decimal("5100")),
        CatModelKPI("KPI-FL-HU-250",  zone_fl_hu, ReturnPeriod.RP_250YR, Decimal("12400"), Decimal("8900")),
        CatModelKPI("KPI-FL-HU-500",  zone_fl_hu, ReturnPeriod.RP_500YR, Decimal("19500"), Decimal("13200")),
        CatModelKPI("KPI-CA-EQ-100",  zone_ca_eq, ReturnPeriod.RP_100YR, Decimal("3200"),  Decimal("3200")),
        CatModelKPI("KPI-CA-EQ-250",  zone_ca_eq, ReturnPeriod.RP_250YR, Decimal("6800"),  Decimal("6800")),
        CatModelKPI("KPI-CA-EQ-500",  zone_ca_eq, ReturnPeriod.RP_500YR, Decimal("11500"), Decimal("11500")),
        CatModelKPI("KPI-TX-WS-100",  zone_tx_ws, ReturnPeriod.RP_100YR, Decimal("850"),   Decimal("850")),
        CatModelKPI("KPI-TX-WS-250",  zone_tx_ws, ReturnPeriod.RP_250YR, Decimal("1600"),  Decimal("1600")),
        CatModelKPI("KPI-TX-WS-500",  zone_tx_ws, ReturnPeriod.RP_500YR, Decimal("2800"),  Decimal("2800")),
    ]

    # ── cat XL treaties (Florida hurricane only) ──────────────────────────────
    treaties = [
        CatXLTreaty("CXLT-FL-HU-L1", Peril.HURRICANE, "FL", Decimal("5000"),  Decimal("10000"), Decimal("0.60")),
        CatXLTreaty("CXLT-FL-HU-L2", Peril.HURRICANE, "FL", Decimal("15000"), Decimal("25000"), Decimal("0.45")),
    ]

    log.debug(
        "seed_data: %d risks (%d FL, %d CA, %d TX), %d KPIs, %d treaties",
        len(all_risks), len(fl_risks), len(ca_risks), len(tx_risks),
        len(kpis), len(treaties),
    )
    return all_risks, kpis, treaties
