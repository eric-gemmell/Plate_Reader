import string
import numpy as np
import pytest
from plate_reader.io.import_plate_data import load_plate_reader_data

FILES_DIR = "tests/files"

EXPECTED_WELL_IDS = [
    f"{row}{col}"
    for row in string.ascii_uppercase[:8]
    for col in range(1, 13)
]


def test_load_xlsx_file():
    data = load_plate_reader_data(f"{FILES_DIR}/EGG_35_pNPS_4_1.xlsx")
    assert data is not None


def test_load_asc_file():
    data = load_plate_reader_data(
        f"{FILES_DIR}/2024_06_24_EGG_ASTB_CV_Lysate_pt1.asc"
    )
    assert data is not None


def test_load_txt_file():
    data = load_plate_reader_data(
        f"{FILES_DIR}/2024_04_09_EGG_ASTB_Assay_attempt_3_part_1.txt"
    )
    assert data is not None


def test_load_csv_file():
    data = load_plate_reader_data(f"{FILES_DIR}/SSM_1.csv")
    assert data is not None


def test_load_endpoint_xlsx_wells():
    plate = load_plate_reader_data(f"{FILES_DIR}/EGG_28_GlcNAc_24h_1of4.xlsx")
    assert plate is not None

    assert set(plate.wells.keys()) == set(EXPECTED_WELL_IDS), (
        f"Expected 96 wells (A1-H12), got: {sorted(plate.wells.keys())}"
    )

    for well_id in EXPECTED_WELL_IDS:
        well = plate.wells[well_id]
        assert len(well.time) == 1 and well.time[0] == 0, (
            f"Well {well_id}: expected time=[0], got {well.time}"
        )
        assert len(well.absorbance) == 1, (
            f"Well {well_id}: expected single absorbance value, got {well.absorbance}"
        )
        assert np.isfinite(well.absorbance[0]), (
            f"Well {well_id}: absorbance is not finite: {well.absorbance[0]}"
        )


def test_unsupported_format_raises():
    with pytest.raises(ValueError, match="Unsupported file format"):
        load_plate_reader_data(f"{FILES_DIR}/dummy.xyz")
