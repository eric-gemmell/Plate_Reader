"""End-to-end acceptance test for the extended-dynamic-range spectral assay.

Rows A-C of EGG_50 are a 12-point pNP standard curve run in triplicate,
5 mM down to 0.005 mM. Reading them back through the three-rung ladder is
what proves the whole pipeline.
"""
import os

import numpy as np
import pytest

from plate_reader import (
    AssayConfig,
    Experiment,
    concentration_equations,
    import_layout,
    load_plate_reader_data,
    process_plate_data,
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data", "EGG_50")
SPECTRUM_FILE = os.path.join(DATA_DIR, "EGG_50_Clariostar_reaction_progression.xlsx")
LAYOUT_FILE = os.path.join(DATA_DIR, "MTP Layout.xlsx")

STANDARDS = [5.0, 4.0, 3.0, 2.0, 1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005]


@pytest.fixture(scope="module")
def processed():
    plate = load_plate_reader_data(SPECTRUM_FILE)
    config = AssayConfig(
        conc_fn=concentration_equations.tiered_beer_lambert(
            concentration_equations.PNP_LADDER, cutoff=2.0
        )
    )
    return process_plate_data(plate, config)


@pytest.mark.parametrize("column,nominal", enumerate(STANDARDS, start=1))
def test_standards_are_recovered_within_five_percent(processed, column, nominal):
    measured = [
        processed.wells[f"{row}{column}"].concentration[0] for row in "ABC"
    ]
    assert np.mean(measured) == pytest.approx(nominal, rel=0.05)


def test_the_ladder_spans_three_orders_of_magnitude(processed):
    top = np.mean([processed.wells[f"{r}1"].concentration[0] for r in "ABC"])
    bottom = np.mean([processed.wells[f"{r}12"].concentration[0] for r in "ABC"])
    assert top > 4.5           # well beyond the 0.2 mM single-wavelength ceiling
    assert bottom < 0.01


def test_every_well_gets_a_concentration_trace(processed):
    for well in processed.wells.values():
        assert well.concentration.shape == well.time.shape


def test_reaction_wells_produce_rates(processed):
    # Row D holds the enzyme reactions; they should give finite rates.
    rates = [processed.wells[f"D{c}"].rate for c in range(1, 5)]
    assert all(r is not None and np.isfinite(r) for r in rates)


def test_experiment_groups_results_by_layout_label(processed):
    experiment = Experiment(processed, import_layout(LAYOUT_FILE))
    nested = experiment.build_nested_rates_dict()
    assert nested  # labels from the layout came through
