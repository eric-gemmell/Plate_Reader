import pytest
import string
import matplotlib
matplotlib.use("Agg")

import plate_reader as pr
from plate_reader.visualization.display_functions import plot_single_values


FULL_PLATE = {
    f"{row}{col}": 1.0
    for row in string.ascii_uppercase[:8]
    for col in range(1, 13)
}


def test_accepts_title_and_full_plate():
    plot_single_values(title="Test Plot", values=FULL_PLATE)


def test_accepts_empty_values():
    plot_single_values(title="Empty", values={})


def test_title_must_be_string():
    with pytest.raises(TypeError):
        plot_single_values(title=123, values=FULL_PLATE)


def test_values_must_be_dict():
    with pytest.raises(TypeError):
        plot_single_values(title="Bad values", values=list(FULL_PLATE.items()))


def test_dict_values_must_be_numeric():
    bad = {k: "high" for k in FULL_PLATE}
    with pytest.raises(TypeError):
        plot_single_values(title="Bad values", values=bad)


def test_accessible_from_visualization():
    pr.visualization.plot_single_values(title="Via visualization", values=FULL_PLATE)
