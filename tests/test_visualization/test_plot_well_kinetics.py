import pytest
import numpy as np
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


@pytest.fixture(params=["mock_slow", "mock_fast", "EGG_35_24h_GlcNAc4", "EGG_35_GlcNAc_4"])
def kinetic_plate(request):
    if request.param == "mock_slow":
        return mock_generators.generate_kinetic_plate(slope=0.005, stdev=0.001)
    if request.param == "mock_fast":
        return mock_generators.generate_kinetic_plate(slope=0.05, stdev=0.001)
    plate = pr.load_plate_reader_data(str(FILES / f"{request.param}.xlsx"))
    return pr.process_plate_data(plate, config=pNPS_assay)


def test_plot_well_kinetics_passes_correct_values(kinetic_plate):
    with patch("plate_reader.visualization.kinetics.plot_slopes") as mock_plot:
        pr.visualization.plot_well_kinetics(kinetic_plate)

        mock_plot.assert_called_once()
        data = mock_plot.call_args.kwargs["data"]
        annotations = mock_plot.call_args.kwargs["annotations"]

        assert isinstance(data, list)
        plate = data[0]

        for well_id, well_data in kinetic_plate.wells.items():
            if well_data.concentration is None:
                continue
            assert well_id in plate
            assert np.array_equal(plate[well_id]["time"], well_data.time)
            assert np.array_equal(plate[well_id]["values"], well_data.concentration, equal_nan=True)

            if well_data.status == "good":
                assert plate[well_id]["colour"] == "darkblue"
            else:
                assert plate[well_id]["colour"] == "darkred"

            if well_data.status == "good" and well_data.slope is not None:
                stop = well_data.stop_index if well_data.stop_index is not None else len(well_data.time)
                assert np.array_equal(plate[well_id]["trendline_time"], well_data.time[:stop])
                assert np.array_equal(
                    plate[well_id]["trendline_values"],
                    well_data.slope * well_data.time[:stop] + well_data.intercept
                )
                assert well_id in annotations
