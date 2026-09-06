import pytest
import matplotlib
matplotlib.use("Agg")

from pathlib import Path
from unittest.mock import patch

import plate_reader as pr

FILES = Path(__file__).parent.parent / "files"

pNPS_assay = pr.AssayConfig(
    conc_fn=pr.concentration_equations.beer_lambert(
        wavelength=405, blank=0.042, unit_absorption=10.801, volume=200.0, cutoff=3,
    ),
    kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=200.0),
)


def test_plot_reaction_vs_hydrolysis_net_rate():
    reaction_plate = pr.process_plate_data(
        pr.load_plate_reader_data(str(FILES / "EGG_35_pNPS_4_1.xlsx")),
        config=pNPS_assay,
    )
    hydrolysis_plate = pr.process_plate_data(
        pr.load_plate_reader_data(str(FILES / "EGG_35_pNPS_4_2.xlsx")),
        config=pNPS_assay,
    )

    with patch("plate_reader.visualization.kinetics.plot_slopes") as mock_plot:
        pr.visualization.plot_reaction_vs_hydrolysis(reaction_plate, hydrolysis_plate)

        mock_plot.assert_called_once()
        annotations = mock_plot.call_args.kwargs["annotations"]
        data = mock_plot.call_args.kwargs["data"]

        assert isinstance(data, list) and len(data) == 2
        rxn_dict, hydro_dict = data[0], data[1]

        for well_id in reaction_plate.wells:
            rxn = reaction_plate.get_well_data(well_id)
            hydro = hydrolysis_plate.get_well_data(well_id)

            both_good = (
                rxn and rxn.status == "good" and rxn.rate is not None and
                hydro and hydro.status == "good" and hydro.rate is not None
            )

            if both_good:
                assert well_id in annotations
                net_rate = rxn.rate - hydro.rate
                assert annotations[well_id] == f"Net Rate: {net_rate:.2E} U"

            if rxn and rxn.concentration is not None:
                assert rxn_dict[well_id]["colour"] == ("steelblue" if rxn.status == "good" else "darkred")

            if hydro and hydro.concentration is not None:
                assert hydro_dict[well_id]["colour"] == ("grey" if hydro.status == "good" else "darkred")
