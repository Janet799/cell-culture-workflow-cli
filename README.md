# Cell Culture & Assay Workflow CLI

A lightweight, dependency-free Python command-line utility for automating routine cell-culture seeding calculations, Transwell compartment setups, $C_1V_1 = C_2V_2$ reagent dilutions, and CSV plate-plan exports.

## Features
- **Multi-Well & Transwell Seeding Planner:** Supports standard 6/12/24-well plates and Nunc Transwell inserts (upper, lower, or dual-compartment seeding) with automatic selection between **full pre-mix** ($\ge 5\%$ stock ratio) and **partial pre-mix** ($< 5\%$ stock ratio) to prevent uneven cell settling.
- **Stock Inventory Verification:** Checks available suspension volume against total cell demand and flags shortages before pipetting begins.
- **Reagent Dilution Calculator:** Computes stock and diluent volumes via $C_1V_1 = C_2V_2$ with concentration overflow warnings.
- **CSV Export for Bench & ELN Logs:** Exports structured seeding plans (`SeedingPlan`) directly to `.csv`.

## Project Structure
```text
.
├── cli.py                # Interactive command-line interface
├── lab_calc.py           # Core calculation functions, SeedingPlan dataclass, and CSV export
├── tests/
│   └── test_lab_calc.py  # Automated pytest unit test suite
└── README.md
```

## Quick Start
Requires Python 3.9+ (standard library only; no external packages needed to run the CLI).

```bash
python cli.py
```

## Running Tests
```bash
pip install pytest
python -m pytest -v
```