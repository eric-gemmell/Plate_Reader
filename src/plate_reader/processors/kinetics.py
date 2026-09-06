import numpy as np

from ..models import PlateData, WellData, WellID, AssayConfig

# Fields a kinetics_fn is allowed to set on a WellData when it returns a dict.
_KINETIC_FIELDS = ("rate", "slope", "intercept", "r_squared", "status")


def compute_concentration_well(well_data: WellData, config: AssayConfig) -> WellData:
    """Apply ``config.conc_fn`` to every timepoint of one well.

    The function sees one spectrum at a time and returns one concentration.
    A NaN means the reading could not be trusted (every wavelength saturated,
    say), so the first NaN is where the usable data stops.
    """
    well_data.config = config

    n_times = well_data.absorbance.shape[0]
    well_data.concentration = np.array(
        [config.conc_fn(well_data.spectrum_at(i)) for i in range(n_times)],
        dtype=np.float64,
    )

    unusable = np.flatnonzero(~np.isfinite(well_data.concentration))
    if unusable.size:
        well_data.stop_index = int(unusable[0])
        well_data.status = "saturated"
    else:
        well_data.stop_index = None
        if well_data.status == "unknown":
            well_data.status = "good"

    return well_data


def compute_concentration(plate_data: PlateData, config: AssayConfig) -> PlateData:
    plate_data.config = config
    for well_data in plate_data.wells.values():
        compute_concentration_well(well_data, config)
    return plate_data


def compute_kinetics_well(
    well_data: WellData,
    config: AssayConfig,
    well_id: str = "",
) -> WellData:
    """Hand the whole trace to ``config.kinetics_fn`` and store what it returns.

    The function does its own fitting, so it is given the full time and
    concentration arrays - NaNs included - and decides what to do with them.
    It may return a number (the rate), a dict of fields, or None if the well
    cannot be fitted.
    """
    if well_data.concentration is None:
        well_data.status = "error"
        return well_data

    result = config.kinetics_fn(well_data.time, well_data.concentration)

    if result is None:
        print(f"failed to compute kinetics for well {well_id}")
        well_data.status = "insufficient_points"
        return well_data

    if isinstance(result, dict):
        unknown = set(result) - set(_KINETIC_FIELDS)
        if unknown:
            raise ValueError(
                f"kinetics_fn returned unknown field(s) {sorted(unknown)}; "
                f"expected any of {list(_KINETIC_FIELDS)}"
            )
        for name, value in result.items():
            setattr(well_data, name, value)
        if well_data.slope is None:
            well_data.slope = well_data.rate
    else:
        well_data.rate = float(result)
        well_data.slope = well_data.rate

    if well_data.status in ("unknown", "good", "saturated"):
        well_data.status = "good"

    return well_data


def compute_kinetics(plate_data: PlateData, config: AssayConfig) -> PlateData:
    for well_id, well_data in plate_data.wells.items():
        compute_kinetics_well(well_data, config, well_id=well_id)
    return plate_data


def process_plate_data(plate_data: PlateData, config: AssayConfig) -> PlateData:
    compute_concentration(plate_data, config)
    compute_kinetics(plate_data, config)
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
            absorbance=rxn_data.absorbance.copy(),
            wavelengths=rxn_data.wavelengths.copy(),
        )
        corrected_data.rate = corrected_rate
        corrected_data.slope = corrected_rate
        corrected_data.status = "corrected"

        corrected_plate.add_well_data(well_id, corrected_data)

    return corrected_plate
