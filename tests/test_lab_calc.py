import pytest

from lab_calc import (
    build_seeding_plan,
    dilution_calc,
    export_plans_csv,
    seeding_calc,
    viable_cells,
)


def test_viable_cells_default_and_custom():
    assert viable_cells(2_000_000) == pytest.approx(1_800_000.0)
    assert viable_cells(2_000_000, 87.4) == pytest.approx(1_748_000.0)


def test_seeding_calc_standard_plate():
    stock_uL, medium_mL = seeding_calc(
        cell_density_1e6_per_mL=2.5,
        area_cm2=9.6,
        total_volume_mL=2.0,
        seeding_density=5000,
    )
    assert stock_uL == pytest.approx(19.2)
    assert medium_mL == pytest.approx(1.9808)


def test_build_seeding_plan_selects_partial_premix_for_small_stock():
    plan = build_seeding_plan(
        plate_name="Nunc Transwell insert (12-well)",
        compartment="Insert (upper chamber)",
        area_cm2=1.1,
        final_vol_mL=0.5,
        n_wells=6,
        cell_density_1e6_per_mL=2.5,
        seeding_density=5000,
    )
    assert plan.method == "partial_premix"
    assert plan.stock_uL_per_well == pytest.approx(2.2)
    assert plan.total_stock_uL == pytest.approx(13.2)


def test_dilution_calc():
    v1, diluent = dilution_calc(c1=10.0, c2=1.0, v2=100.0)
    assert v1 == pytest.approx(10.0)
    assert diluent == pytest.approx(90.0)


def test_export_plans_csv(tmp_path):
    plan = build_seeding_plan("6-well plate", "Well", 9.6, 2.0, 4, 1.0, 10000)
    out = export_plans_csv([plan], tmp_path / "plan.csv")
    content = out.read_text(encoding="utf-8")
    assert "plate_name,compartment,n_wells" in content
    assert "6-well plate,Well,4" in content