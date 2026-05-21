import numpy as np
from scipy.stats import linregress

from ..models import PlateData, WellData, WellID, AssayConfig


def concentration_from_absorption(abs_vals: float, blank_abs: float, unit_abs: float, volume: float):
    return ((abs_vals - blank_abs) / unit_abs) * (200.0 / volume)


def compute_concentration_well(well_data: WellData, config: AssayConfig) -> WellData:
    well_data.config = config

    abs_vals = well_data.absorbance

    # Find saturation point if cutoff is set
    if config.absorption_cutoff is not None:
        saturated_indices = np.where(abs_vals >= config.absorption_cutoff)[0]
        if len(saturated_indices) > 0:
            well_data.stop_index = saturated_indices[0]
            well_data.status = "saturated"

    # Compute concentration
    well_data.concentration = concentration_from_absorption(
        abs_vals, config.blank_absorption, config.unit_absorption, config.volume
    )

    if well_data.status == "unknown":
        well_data.status = "good"

    return well_data


def compute_concentration(plate_data: PlateData, config: AssayConfig) -> PlateData:
    plate_data.config = config
    for well_id, well_data in plate_data.wells.items():
        compute_concentration_well(well_data, config)

    return plate_data


def compute_kinetics_well(
    well_data: WellData,
    min_points: int = 2,
    well_id: str = ""
) -> WellData:
    if well_data.concentration is None:
        well_data.status = "error"
        return well_data

    # Determine which points to use
    if well_data.stop_index is not None:
        end_idx = well_data.stop_index
    else:
        end_idx = len(well_data.time)

    if end_idx < min_points:
        print(f"failed to compute kinetics for well {well_id}, insufficient ({end_idx} out of {min_points}) points")
        well_data.status = "insufficient_points"
        return well_data

    time_fit = well_data.time[:end_idx]
    conc_fit = well_data.concentration[:end_idx]

    # Remove any NaN or inf values
    valid_mask = np.isfinite(time_fit) & np.isfinite(conc_fit)
    time_fit = time_fit[valid_mask]
    conc_fit = conc_fit[valid_mask]

    if len(time_fit) < min_points:
        well_data.status = "insufficient_valid_points"
        return well_data

    slope, intercept, r_value, p_value, std_err = linregress(time_fit, conc_fit)
    well_data.rate = float(slope*60*1000*well_data.config.volume*1e-6)
    well_data.slope = float(slope)  # Alias for compatibility
    well_data.intercept = float(intercept)
    well_data.r_squared = float(r_value ** 2)
    well_data.status = "good"

    return well_data


def compute_kinetics(
    plate_data: PlateData,
    min_points: int = 2
) -> PlateData:
    for well_id, well_data in plate_data.wells.items():
        compute_kinetics_well(well_data, min_points=min_points, well_id=well_id)

    return plate_data


def process_plate_data(
    plate_data: PlateData,
    config: AssayConfig,
    min_points: int = 2
) -> PlateData:
    compute_concentration(plate_data, config)
    compute_kinetics(plate_data, min_points=min_points)
    return plate_data


def correct_for_hydrolysis(
    reaction_plate: PlateData,
    hydrolysis_plate: PlateData,
    min_rate: float = 0.0
) -> PlateData:
    corrected_plate = PlateData(
        plate_name=f"{reaction_plate.plate_name}_corrected",
        config=reaction_plate.config
    )

    for well_id in reaction_plate.wells:
        rxn_data = reaction_plate.get_well_data(well_id)
        hydro_data = hydrolysis_plate.get_well_data(well_id)

        if rxn_data is None or hydro_data is None:
            continue

        if rxn_data.rate is None or hydro_data.rate is None:
            continue

        # Compute corrected rate
        corrected_rate = max(min_rate, rxn_data.rate - hydro_data.rate)

        # Create new WellData with corrected rate
        corrected_data = WellData(
            time=rxn_data.time.copy(),
            absorbance=rxn_data.absorbance.copy()
        )
        corrected_data.rate = corrected_rate
        corrected_data.slope = corrected_rate
        corrected_data.status = "corrected"

        corrected_plate.add_well_data(well_id, corrected_data)

    return corrected_plate
