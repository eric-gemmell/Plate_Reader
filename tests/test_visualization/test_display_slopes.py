import pytest
import string
import numpy as np
import matplotlib
matplotlib.use("Agg")

from plate_reader.visualization.display_functions import plot_slopes


TIME = np.array([0.0, 15.0, 30.0, 45.0, 60.0])


def make_well(colour=None, with_trendline=False):
    entry = {
        "time": TIME.copy(),
        "values": np.array([0.0, 0.2, 0.55, 0.7, 1.0]),
    }
    if colour is not None:
        entry["colour"] = colour
    if with_trendline:
        entry["trendline_time"] = TIME.copy()
        entry["trendline_values"] = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
    return entry


def make_truncated_well(colour=None):
    entry = {
        "time": TIME.copy(),
        "values": np.array([0.0, 0.2, 0.55, 0.7, 1.0]),
        "trendline_time": TIME[:3].copy(),
        "trendline_values": np.array([0.0, 0.25, 0.5]),
    }
    if colour is not None:
        entry["colour"] = colour
    return entry


def make_noisy_well(slope, stdev, rng, colour=None):
    time = TIME.copy()
    values = slope * time + rng.normal(0, stdev, len(time))
    entry = {
        "time": time,
        "values": values,
        "trendline_time": time.copy(),
        "trendline_values": slope * time,
    }
    if colour is not None:
        entry["colour"] = colour
    return entry


def make_plate(well_colour=None, with_trendline=False):
    return {
        f"{row}{col}": make_well(colour=well_colour, with_trendline=with_trendline)
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }


def make_noisy_plate(slope, stdev, well_colour, seed=42):
    rng = np.random.default_rng(seed)
    return {
        f"{row}{col}": make_noisy_well(slope, stdev, rng, colour=well_colour)
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }


FULL_ANNOTATIONS = {
    f"{row}{col}": f"{row}{col}"
    for row in string.ascii_uppercase[:8]
    for col in range(1, 13)
}


# --- Valid inputs ---

def test_accepts_valid_inputs():
    # no colour — uses default
    plot_slopes(title="Test", x_label="Time (s)", y_label="Conc (mM)", data=[make_plate()])

    # per-well colour
    plot_slopes(title="Coloured", x_label="Time (s)", y_label="Conc (mM)",
                data=[make_plate(well_colour="steelblue")])

    # two plates, different per-well colours
    plot_slopes(title="Overlay", x_label="Time (s)", y_label="Conc (mM)",
                data=[make_plate(well_colour="grey"), make_plate(well_colour="steelblue")])

    # with trendline
    plot_slopes(title="Trendline", x_label="Time (s)", y_label="Conc (mM)",
                data=[make_plate(with_trendline=True)])

    # empty
    plot_slopes(title="Empty", x_label="Time (s)", y_label="Conc (mM)", data=[])


def test_accepts_truncated_trendline():
    plate = {
        f"{row}{col}": make_truncated_well(colour="steelblue")
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }
    plot_slopes(title="Truncated", x_label="Time (s)", y_label="Conc (mM)", data=[plate])


def test_accepts_annotations():
    plot_slopes(title="Annotated", x_label="Time (s)", y_label="Conc (mM)",
                data=[make_plate()], annotations=FULL_ANNOTATIONS)


def test_two_noisy_plates_overlaid_with_annotations():
    fast_plate = make_noisy_plate(slope=2.0, stdev=0.1, well_colour="steelblue")
    slow_plate = make_noisy_plate(slope=0.2, stdev=0.1, well_colour="grey")
    annotations = {f"{row}{col}": "2.00E+00" for row in string.ascii_uppercase[:8] for col in range(1, 13)}

    plot_slopes(title="Fast vs Slow", x_label="Time (s)", y_label="Conc (mM)",
                data=[fast_plate, slow_plate], annotations=annotations)


# --- Invalid top-level params ---

def test_rejects_invalid_top_level_params():
    with pytest.raises(TypeError):
        plot_slopes(title=99, x_label="Time (s)", y_label="Conc", data=[make_plate()])
    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label=99, y_label="Conc", data=[make_plate()])
    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="Time (s)", y_label=99, data=[make_plate()])
    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="Time (s)", y_label="Conc", data=make_plate())
    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="Time (s)", y_label="Conc",
                    data=[make_plate()], annotations=["A1", "rate"])


# --- Invalid well entries ---

def test_rejects_invalid_well_entries():
    with pytest.raises(KeyError):
        plot_slopes(title="T", x_label="X", y_label="Y",
                    data=[{"A1": {"values": np.array([1.0])}}])

    with pytest.raises(KeyError):
        plot_slopes(title="T", x_label="X", y_label="Y",
                    data=[{"A1": {"time": np.array([0.0])}}])

    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="X", y_label="Y",
                    data=[{"A1": {**make_well(), "colour": 123}}])

    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="X", y_label="Y",
                    data=[{"A1": {**make_well(), "trendline_time": [0.0, 1.0]}}])

    with pytest.raises(TypeError):
        plot_slopes(title="T", x_label="X", y_label="Y",
                    data=[{"A1": {**make_well(), "trendline_values": [0.0, 1.0]}}])
