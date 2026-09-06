import pytest
import matplotlib
matplotlib.use("Agg")

from pathlib import Path
from unittest.mock import patch

import plate_reader as pr
from plate_reader.testing import mock_generators

FILES = Path(__file__).parent.parent / "files"

pNPS_assay = pr.AssayConfig(
    conc_fn=pr.concentration_equations.beer_lambert(
        wavelength=405, blank=0.042, unit_absorption=10.801, volume=200.0, cutoff=3,
    ),
    kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=200.0),
)


@pytest.fixture(params=["mock", "EGG_35_GlcNAc_4"])
def plate_data(request):
    if request.param == "mock":
        return mock_generators.generate_single_value_plate(value=1.0)
    plate = pr.load_plate_reader_data(str(FILES / f"{request.param}.xlsx"))
    return pr.process_plate_data(plate, config=pNPS_assay)


@pytest.fixture(params=["mock_kinetic", "EGG_35_GlcNAc_4"])
def kinetic_plate_data(request):
    if request.param == "mock_kinetic":
        return mock_generators.generate_kinetic_plate()
    plate = pr.load_plate_reader_data(str(FILES / f"{request.param}.xlsx"))
    return pr.process_plate_data(plate, config=pNPS_assay)


def test_plot_final_concentrations_accessible_top_level():
    mock_plate = mock_generators.generate_single_value_plate(value=1.0)
    with patch("plate_reader.visualization.plates.plot_single_values"):
        pr.plot_final_concentrations(mock_plate)


def test_plot_final_concentrations_passes_correct_values(plate_data):
    with patch("plate_reader.visualization.plates.plot_single_values") as mock_plot:
        pr.visualization.plot_final_concentrations(plate_data)

        mock_plot.assert_called_once()
        values = mock_plot.call_args.kwargs["values"]

        for well_id, well_data in plate_data.wells.items():
            if well_data.concentration is not None and len(well_data.concentration) > 0:
                assert well_id in values
                assert values[well_id] == pytest.approx(well_data.concentration[-1], nan_ok=True)


def test_plot_final_concentrations_no_concentrations(capsys):
    plate = mock_generators.generate_unprocessed_plate()
    pr.visualization.plot_final_concentrations(plate)
    assert "not been calculated" in capsys.readouterr().out


def test_plot_rates_passes_correct_values(kinetic_plate_data):
    with patch("plate_reader.visualization.plates.plot_single_values") as mock_plot:
        pr.visualization.display_rates(kinetic_plate_data)

        mock_plot.assert_called_once()
        values = mock_plot.call_args.kwargs["values"]

        for well_id, well_data in kinetic_plate_data.wells.items():
            if well_data.rate is not None:
                assert well_id in values
                assert values[well_id] == pytest.approx(well_data.rate)


def test_display_rates_no_rates(capsys):
    plate = mock_generators.generate_single_value_plate()
    pr.visualization.display_rates(plate)
    assert "not been calculated" in capsys.readouterr().out
