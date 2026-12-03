"""Core wet-lab calculation functions for cell culture and reagent preparation."""

from __future__ import annotations
import csv
from dataclasses import asdict, dataclass
from pathlib import Path

PLATES: dict[str, dict] = {
    "1": {"name": "6-well plate",                    "area_cm2": 9.6,  "type": "standard",  "medium_mL": 2.0},
    "2": {"name": "12-well plate",                   "area_cm2": 3.8,  "type": "standard",  "medium_mL": 1.0},
    "3": {"name": "24-well plate",                   "area_cm2": 1.9,  "type": "standard",  "medium_mL": 0.5},
    "4": {"name": "Nunc Transwell insert (6-well)",  "area_cm2": 4.2,  "type": "transwell", "insert_mL": 2.0, "well_mL": 2.5},
    "5": {"name": "Nunc Transwell insert (12-well)", "area_cm2": 1.1,  "type": "transwell", "insert_mL": 0.5, "well_mL": 1.0},
    "6": {"name": "Nunc Transwell insert (24-well)", "area_cm2": 0.33, "type": "transwell", "insert_mL": 0.2, "well_mL": 0.5},
}

DEFAULT_SEEDING_DENSITY = 5000   # cells / cm2
FULL_PREMIX_RATIO = 0.05         # >= 5% stock-to-well ratio allows single-step pre-mix


@dataclass(frozen=True)
class SeedingPlan:
    plate_name: str
    compartment: str
    n_wells: int
    area_cm2: float
    final_vol_mL: float
    cells_per_well: float
    stock_uL_per_well: float
    medium_uL_per_well: float
    total_stock_uL: float
    total_medium_mL: float
    method: str


def viable_cells(total_cells: float, viability_percent: float = 90.0) -> float:
    """Return viable cell count from total counted cells and viability percentage."""
    if total_cells < 0 or not (0 <= viability_percent <= 100):
        raise ValueError("Invalid cell count or viability percentage.")
    return total_cells * (viability_percent / 100.0)


def seeding_calc(
    cell_density_1e6_per_mL: float,
    area_cm2: float,
    total_volume_mL: float,
    seeding_density: float,
) -> tuple[float, float]:
    """Return (stock_uL, medium_mL) required per well."""
    if min(cell_density_1e6_per_mL, area_cm2, total_volume_mL, seeding_density) <= 0:
        raise ValueError("All parameters must be positive.")
    cells_per_mL = cell_density_1e6_per_mL * 1e6
    cells_needed = seeding_density * area_cm2
    stock_mL = cells_needed / cells_per_mL
    stock_uL = stock_mL * 1000.0
    medium_mL = total_volume_mL - stock_mL
    return stock_uL, medium_mL


def build_seeding_plan(
    plate_name: str,
    compartment: str,
    area_cm2: float,
    final_vol_mL: float,
    n_wells: int,
    cell_density_1e6_per_mL: float,
    seeding_density: float = DEFAULT_SEEDING_DENSITY,
) -> SeedingPlan:
    """Build a structured SeedingPlan with pre-mix strategy selection."""
    if n_wells <= 0:
        raise ValueError("Number of wells must be positive.")
    stock_uL, medium_mL = seeding_calc(cell_density_1e6_per_mL, area_cm2, final_vol_mL, seeding_density)
    well_vol_uL = final_vol_mL * 1000.0
    ratio = stock_uL / well_vol_uL
    method = "full_premix" if ratio >= FULL_PREMIX_RATIO else "partial_premix"
    return SeedingPlan(
        plate_name=plate_name,
        compartment=compartment,
        n_wells=n_wells,
        area_cm2=area_cm2,
        final_vol_mL=final_vol_mL,
        cells_per_well=seeding_density * area_cm2,
        stock_uL_per_well=round(stock_uL, 2),
        medium_uL_per_well=round(medium_mL * 1000.0, 2),
        total_stock_uL=round(stock_uL * n_wells, 2),
        total_medium_mL=round(medium_mL * n_wells, 3),
        method=method,
    )


def dilution_calc(c1: float, c2: float, v2: float) -> tuple[float, float]:
    """Calculate (stock_vol, diluent_vol) using C1 * V1 = C2 * V2."""
    if min(c1, c2, v2) <= 0:
        raise ValueError("Concentrations and final volume must be positive.")
    v1 = (c2 * v2) / c1
    diluent = v2 - v1
    return v1, diluent


def export_plans_csv(plans: list[SeedingPlan], output_path: str | Path) -> Path:
    """Write one or more SeedingPlan records to a CSV file for bench/ELN logging."""
    path = Path(output_path)
    if not plans:
        raise ValueError("No seeding plans provided to export.")
    fieldnames = list(asdict(plans[0]).keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for plan in plans:
            writer.writerow(asdict(plan))
    return path