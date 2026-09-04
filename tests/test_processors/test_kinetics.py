import plate_reader as pr
from plate_reader.io.import_plate_data import load_plate_reader_data
from plate_reader.processors import compute_concentration, process_plate_data

FILES_DIR = "tests/files"


def _load_endpoint_plate():
    plate_data = load_plate_reader_data(f"{FILES_DIR}/EGG_28_GlcNAc_24h_1of4.xlsx")
    assert plate_data is not None
    return plate_data


def _default_config():
    return pr.AssayConfig()


def test_compute_concentration_endpoint():
    plate_data = _load_endpoint_plate()
    config = _default_config()

    compute_concentration(plate_data, config)

    for well_id, well_data in plate_data.wells.items():
        assert well_data.concentration is not None, f"Well {well_id} has no concentration"
        assert len(well_data.concentration) > 0, f"Well {well_id} concentration is empty"


def test_process_plate_data_endpoint_concentrations():
    plate_data = _load_endpoint_plate()
    config = _default_config()

    process_plate_data(plate_data, config)

    for well_id, well_data in plate_data.wells.items():
        assert well_data.concentration is not None, f"Well {well_id} has no concentration"
        assert len(well_data.concentration) > 0, f"Well {well_id} concentration is empty"
