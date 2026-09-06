import string
import numpy as np
import pytest
import plate_reader as pr
from plate_reader.models.plate import Well, WellType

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


def make_experiment():
    plate = pr.PlateData(plate_name="test")
    layout_dict = {}
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            well_id = f"{row}{col}"
            plate.add_well_data(well_id, make_concentration_well(r, col))
            layout_dict[well_id] = Well(WellType.EXPERIMENT, label=well_id)
    layout = pr.PlateLayout(layout_dict=layout_dict)
    return pr.Experiment(plate_data=plate, plate_layout=layout)


def test_build_nested_concentration_dict_default_returns_last():
    exp = make_experiment()
    result = exp.build_nested_concentration_dict()
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            well_id = f"{row}{col}"
            expected = 4 * col + r
            assert result["Experiment"][well_id] == [pytest.approx(expected)]


def test_build_nested_concentration_dict_at_time():
    exp = make_experiment()
    result = exp.build_nested_concentration_dict(time=30.0)
    for r, row in enumerate(string.ascii_uppercase[:8]):
        for col in range(1, 13):
            well_id = f"{row}{col}"
            expected = 1 * col + r
            assert result["Experiment"][well_id] == [pytest.approx(expected)]


def test_build_nested_concentration_dict_time_not_found_raises():
    exp = make_experiment()
    with pytest.raises(ValueError):
        exp.build_nested_concentration_dict(time=35.0)
