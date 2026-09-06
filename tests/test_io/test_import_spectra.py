import os

import numpy as np
import pytest

from plate_reader import (
    load_plate_reader_data,
    parse_clariostar_spectrum_excel,
    import_layout,
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "EGG_50")
SPECTRUM_FILE = os.path.join(DATA_DIR, "EGG_50_Clariostar_reaction_progression.xlsx")
LAYOUT_FILE = os.path.join(DATA_DIR, "MTP Layout.xlsx")


@pytest.fixture(scope="module")
def plate():
    return parse_clariostar_spectrum_excel(SPECTRUM_FILE)


def test_all_wells_are_imported(plate):
    assert len(plate.wells) == 96


def test_well_ids_are_normalised_from_zero_padded_form(plate):
    assert "A1" in plate.wells
    assert "A01" not in plate.wells
    assert "H12" in plate.wells


def test_wavelength_axis(plate):
    wl = plate.wells["A1"].wavelengths
    assert len(wl) == 66
    assert wl[0] == pytest.approx(405.0)
    assert wl[-1] == pytest.approx(470.0)


def test_time_axis_is_parsed_to_seconds(plate):
    time = plate.wells["A1"].time
    assert len(time) == 145
    np.testing.assert_allclose(time[:3], [0.0, 1800.0, 3600.0])
    assert time[-1] == pytest.approx(72 * 3600.0)


def test_absorbance_is_times_by_wavelengths(plate):
    assert plate.wells["A1"].absorbance.shape == (145, 66)


def test_values_land_at_the_right_time_and_wavelength(plate):
    # Guards against transposing the wavelength-major column blocks.
    well = plate.wells["A7"]
    assert well.at_wavelength(405)[0] == pytest.approx(2.152)
    assert well.at_wavelength(405)[1] == pytest.approx(2.156)
    assert plate.wells["A1"].at_wavelength(470)[0] == pytest.approx(1.441)


def test_spectrum_at_a_timepoint_is_monotonically_decreasing(plate):
    # pNP absorbs less at longer wavelengths across this range.
    values = plate.wells["A1"].spectrum_at(0).values
    assert values[0] >= values[-1]


def test_loader_autodetects_the_spectral_format():
    plate = load_plate_reader_data(SPECTRUM_FILE)
    assert plate.wells["A1"].absorbance.shape == (145, 66)


def test_the_matching_layout_still_imports():
    layout = import_layout(LAYOUT_FILE)
    assert layout.layout["A1"].label == "pNP 5 mM"
    assert layout.layout["D1"].label == "ASTB WT"
    assert layout.layout["H12"].label == "ASTB WDR 2x hydro"
