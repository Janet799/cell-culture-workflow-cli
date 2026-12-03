"""Interactive CLI for routine cell culture and reagent dilution calculations."""

from __future__ import annotations
from lab_calc import (
    DEFAULT_SEEDING_DENSITY,
    FULL_PREMIX_RATIO,
    PLATES,
    SeedingPlan,
    build_seeding_plan,
    dilution_calc,
    export_plans_csv,
    viable_cells,
)


def get_float(prompt: str, default: float | None = None) -> float:
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        try:
            value = float(raw)
        except ValueError:
            print("  !! Numbers only.")
            continue
        if value <= 0:
            print("  !! Must be greater than zero.")
            continue
        return value


def get_int(prompt: str, default: int | None = None) -> int:
    while True:
        raw = input(prompt).strip()
        if raw == "" and default is not None:
            return default
        if raw.isdigit() and int(raw) > 0:
            return int(raw)
        print("  !! Enter a positive whole number (e.g. 6).")


def get_choice(prompt: str, valid_options: list[str]) -> str:
    while True:
        raw = input(prompt).strip().lower()
        if raw in valid_options:
            return raw
        print(f"  !! Choose one of: {', '.join(valid_options)}")


def yes_no(prompt: str) -> bool:
    return get_choice(f"{prompt} (yes/no): ", ["yes", "y", "no", "n"]) in ("yes", "y")


def print_protocol(plan: SeedingPlan) -> None:
    well_vol_uL = plan.final_vol_mL * 1000.0
    ratio = plan.stock_uL_per_well / well_vol_uL

    print("\n  SEEDING PROTOCOL")
    print("  " + "-" * 48)
    if plan.method == "full_premix":
        total_medium_uL = (well_vol_uL - plan.stock_uL_per_well) * plan.n_wells
        print(f"  METHOD: FULL PRE-MIX (stock is {ratio * 100:.1f}% of well volume)\n")
        print(f"    1. Pipette {plan.total_stock_uL:.1f} uL of cell suspension into a tube.")
        print(f"    2. Add {total_medium_uL:.0f} uL ({total_medium_uL / 1000:.2f} mL) of medium.")
        print("    3. Mix gently by pipetting up and down (do not vortex).")
        print(f"    4. Dispense {well_vol_uL:.0f} uL into each of the {plan.n_wells} wells.")
    else:
        mix_per_well_uL = min(max(plan.stock_uL_per_well * 10.0, 200.0), well_vol_uL * 0.5)
        total_medium_uL = (mix_per_well_uL - plan.stock_uL_per_well) * plan.n_wells
        top_up_mL = (well_vol_uL - mix_per_well_uL) / 1000.0
        print(f"  METHOD: PARTIAL PRE-MIX (stock is {ratio * 100:.1f}% of well volume)\n")
        print(f"    1. Pipette {plan.total_stock_uL:.1f} uL of cell suspension into a tube.")
        print(f"    2. Add {total_medium_uL:.0f} uL of medium.")
        print("    3. Mix gently by pipetting up and down (do not vortex).")
        print(f"    4. Dispense {mix_per_well_uL:.0f} uL of pre-mix into each well.")
        print(f"    5. Top up each well with {top_up_mL:.3f} mL of plain medium.")
    print()


def seeding_tool() -> None:
    print("\n" + "=" * 54)
    print("  CELL SEEDING CALCULATOR")
    print("=" * 54)

    seeding_density = get_int(
        f"\nSeeding density in cells/cm2 [Enter for {DEFAULT_SEEDING_DENSITY}]: ",
        default=DEFAULT_SEEDING_DENSITY,
    )
    cell_density = get_float("Cell density from counter (x10^6/mL), e.g. 2.5: ")
    suspension_mL = get_float("Available suspension volume (mL): ")

    print("\nSelect plate format:")
    for key, p in PLATES.items():
        print(f"  {key}. {p['name']}")
    plate = PLATES[get_choice("\nEnter number (1-6): ", list(PLATES))]
    n_wells = get_int("Number of wells to seed: ")

    if plate["type"] == "standard":
        seeded = [("Well", plate["medium_mL"])]
        plain = []
    else:
        insert = ("Insert (upper chamber)", plate["insert_mL"])
        well = ("Carrier well (lower chamber)", plate["well_mL"])
        print("\nTranswell compartment to seed:")
        print("  a. Insert (upper chamber) only")
        print("  b. Carrier well (lower chamber) only")
        print("  c. Both compartments")
        comp = get_choice("Choice (a/b/c): ", ["a", "b", "c"])
        seeded = {"a": [insert], "b": [well], "c": [insert, well]}[comp]
        plain = {"a": [well], "b": [insert], "c": []}[comp]

    plans: list[SeedingPlan] = []
    for label, volume_mL in seeded:
        plan = build_seeding_plan(
            plate_name=plate["name"],
            compartment=label,
            area_cm2=plate["area_cm2"],
            final_vol_mL=volume_mL,
            n_wells=n_wells,
            cell_density_1e6_per_mL=cell_density,
            seeding_density=seeding_density,
        )
        plans.append(plan)

        print(f"\n  {label.upper()} ({plate['area_cm2']} cm2, {volume_mL} mL/well)")
        print(f"    Cells / well : {plan.cells_per_well:,.0f}")
        print(f"    Stock / well : {plan.stock_uL_per_well:.2f} uL")
        print(f"    Medium / well: {plan.medium_uL_per_well:.2f} uL")
        if plan.medium_uL_per_well < 0:
            print("    !! Stock volume exceeds final well volume; concentrate suspension.")
        else:
            print_protocol(plan)

    for label, volume_mL in plain:
        print(f"  {label} (cell-free): add {volume_mL} mL plain medium/well ({volume_mL * n_wells:.1f} mL total)\n")

    cells_needed = seeding_density * plate["area_cm2"] * n_wells * len(seeded)
    cells_available = cell_density * 1e6 * suspension_mL
    cells_left = cells_available - cells_needed

    print("  STOCK INVENTORY CHECK")
    print("  " + "-" * 48)
    print(f"  Available: {cells_available:,.0f} cells | Needed: {cells_needed:,.0f} cells")
    if cells_left >= 0:
        print(f"  Status   : OK ({cells_left:,.0f} cells remaining)")
    else:
        min_vol = cells_needed / (cell_density * 1e6)
        print(f"  Status   : SHORT by {abs(cells_left):,.0f} cells (need >= {min_vol:.2f} mL)")

    if yes_no("\nExport seeding plan to CSV?"):
        filename = input("Filename [Enter for seeding_plan.csv]: ").strip() or "seeding_plan.csv"
        saved = export_plans_csv(plans, filename)
        print(f"  Saved to {saved.resolve()}")


def dilution_tool() -> None:
    while True:
        print("\n" + "=" * 54)
        print("  REAGENT DILUTION CALCULATOR (C1V1 = C2V2)")
        print("=" * 54)
        name = input("  Reagent name (e.g. vorinostat, anti-CD44): ").strip() or "Reagent"
        c1 = get_float("  Stock concentration C1 (same unit as C2): ")
        c2 = get_float("  Target concentration C2               : ")
        v2 = get_float("  Final volume V2 (uL)                  : ")

        v1, diluent = dilution_calc(c1, c2, v2)
        print(f"\n  {name}: take {v1:.3f} uL stock + {diluent:.3f} uL diluent (total {v2} uL)")
        if v1 > v2:
            print("  !! Warning: C2 exceeds stock concentration C1.")

        if not yes_no("\nCalculate another dilution?"):
            break


def viability_tool() -> None:
    print("\n" + "=" * 54)
    print("  VIABLE CELL COUNT")
    print("=" * 54)
    total = get_float("  Total cells counted: ")
    percent = get_float("  Viability percent [Enter for 90]: ", default=90.0)
    print(f"\n  Viable cells: {viable_cells(total, percent):,.0f}")


def main() -> None:
    while True:
        print("\n" + "=" * 54)
        print("  CELL CULTURE & ASSAY WORKFLOW CLI")
        print("=" * 54)
        print("  1. Cell seeding calculator (multi-well & Transwell)")
        print("  2. Reagent dilution calculator (C1V1 = C2V2)")
        print("  3. Viable cell count")
        print("  0. Quit")
        choice = get_choice("\nSelect option: ", ["0", "1", "2", "3"])
        if choice == "1":
            seeding_tool()
        elif choice == "2":
            dilution_tool()
        elif choice == "3":
            viability_tool()
        else:
            break


if __name__ == "__main__":
    main()