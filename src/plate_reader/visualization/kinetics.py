import numpy as np
from typing import Optional, List, Tuple

from ..models import PlateData, WellID
from .display_functions import plot_slopes


def plot_well_kinetics(
    plate_data: PlateData,
    well_ids: Optional[List[WellID]] = None,
    figsize: Tuple[int, int] = (20, 10),
    filename: Optional[str] = None
) -> None:
    if well_ids is None:
        well_ids = list(plate_data.wells.keys())

    plate = {}
    annotations = {}
    for well_id in well_ids:
        well_data = plate_data.get_well_data(well_id)
        if well_data is None or well_data.concentration is None:
            continue

        entry = {
            "time": well_data.time,
            "values": well_data.concentration,
            "colour": "steelblue" if well_data.status == "good" else "darkred",
        }

        if well_data.status == "good" and well_data.slope is not None:
            stop = well_data.stop_index if well_data.stop_index is not None else len(well_data.time)
            t = well_data.time[:stop]
            entry["trendline_time"] = t
            entry["trendline_values"] = well_data.slope * t + well_data.intercept
            annotations[well_id] = f"Rate: {well_data.rate:.2E} U"

        plate[well_id] = entry

    plot_slopes(
        title=plate_data.plate_name,
        x_label="Time (s)",
        y_label="Concentration (mM)",
        data=[plate],
        annotations=annotations or None,
        figsize=figsize,
        filename=filename,
    )


def plot_reaction_vs_hydrolysis(
    reaction_plate: PlateData,
    hydrolysis_plate: PlateData,
    filename: Optional[str] = None,
    figsize: Tuple[int, int] = (20, 10)
) -> None:
    rxn_dict = {}
    hydro_dict = {}
    annotations = {}

    for well_id in reaction_plate.wells:
        rxn_data = reaction_plate.get_well_data(well_id)
        hydro_data = hydrolysis_plate.get_well_data(well_id)

        if rxn_data and rxn_data.concentration is not None:
            entry = {
                "time": rxn_data.time,
                "values": rxn_data.concentration,
                "colour": "steelblue" if rxn_data.status == "good" else "darkred",
            }
            if rxn_data.status == "good" and rxn_data.slope is not None:
                stop = rxn_data.stop_index if rxn_data.stop_index is not None else len(rxn_data.time)
                t = rxn_data.time[:stop]
                entry["trendline_time"] = t
                entry["trendline_values"] = rxn_data.slope * t + rxn_data.intercept
            rxn_dict[well_id] = entry

        if hydro_data and hydro_data.concentration is not None:
            entry = {
                "time": hydro_data.time,
                "values": hydro_data.concentration,
                "colour": "grey" if hydro_data.status == "good" else "darkred",
            }
            if hydro_data.status == "good" and hydro_data.slope is not None:
                stop = hydro_data.stop_index if hydro_data.stop_index is not None else len(hydro_data.time)
                t = hydro_data.time[:stop]
                entry["trendline_time"] = t
                entry["trendline_values"] = hydro_data.slope * t + hydro_data.intercept
            hydro_dict[well_id] = entry

        both_good = (
            rxn_data and rxn_data.status == "good" and rxn_data.rate is not None and
            hydro_data and hydro_data.status == "good" and hydro_data.rate is not None
        )
        if both_good:
            net_rate = rxn_data.rate - hydro_data.rate
            annotations[well_id] = f"Net Rate: {net_rate:.2E} U"

    plot_slopes(
        title="Reaction vs. Hydrolysis",
        x_label="Time (s)",
        y_label="Concentration (mM)",
        data=[rxn_dict, hydro_dict],
        annotations=annotations or None,
        figsize=figsize,
        filename=filename,
    )

