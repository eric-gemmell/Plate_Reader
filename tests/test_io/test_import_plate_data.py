import pytest
from plate_reader.io.import_plate_data import load_plate_reader_data

FILES_DIR = "tests/files"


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


def test_unsupported_format_raises():
    with pytest.raises(ValueError, match="Unsupported file format"):
        load_plate_reader_data(f"{FILES_DIR}/dummy.xyz")
