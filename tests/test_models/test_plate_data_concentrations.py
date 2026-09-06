import string
import numpy as np
import pytest
import plate_reader as pr

TIMES = [15.0, 30.0, 45.0, 60.0, 75.0]


def make_concentration_well(row_idx, col):
    concs = [i * col + row_idx for i in range(5)]
    well = pr.WellData(
        time=np.array(TIMES, dtype=float),
        absorbance=np.zeros(5),
        wavelengths=np.array([405.0]),
    )
    well.concentration = np.array(concs, dtype=float)
    return well


def make_full_plate():
    plate = pr.PlateData(plate_name="test")
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            plate.add_well_data(f"{row}{col}", make_concentration_well(r, col))
    return plate


def test_get_concentrations_default_returns_last():
    plate = make_full_plate()
    result = plate.get_concentrations()
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            expected = 4 * col + r
            assert result[f"{row}{col}"] == pytest.approx(expected)


def test_get_concentrations_at_time():
    plate = make_full_plate()
    result = plate.get_concentrations(time=30.0)
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            expected = 1 * col + r
            assert result[f"{row}{col}"] == pytest.approx(expected)


def test_get_concentrations_time_not_found_raises():
    plate = make_full_plate()
    with pytest.raises(ValueError):
        plate.get_concentrations(time=35.0)
