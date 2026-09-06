import numpy as np
import pytest

from plate_reader import (
    AssayConfig,
    PlateData,
    WellData,
    compute_concentration,
    compute_kinetics,
    process_plate_data,
    concentration_equations,
)

WAVELENGTHS = np.array([405.0, 445.0, 470.0])
RUNGS = {405: (0.0, 10.0), 445: (0.0, 2.0), 470: (0.0, 0.25)}


def make_plate(absorbance):
    plate = PlateData(plate_name="test")
    plate.add_well_data(
        "A1",
        WellData(
            time=np.arange(absorbance.shape[0], dtype=float) * 60.0,
            absorbance=absorbance,
            wavelengths=WAVELENGTHS.copy(),
        ),
    )
    return plate


def tiered_config():
    return AssayConfig(
        conc_fn=concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    )


def test_conc_fn_is_applied_once_per_timepoint():
    calls = []

    def counting_fn(spectrum):
        calls.append(spectrum[405])
        return spectrum[405]

    plate = make_plate(np.array([[0.1, 0.0, 0.0], [0.2, 0.0, 0.0], [0.3, 0.0, 0.0]]))
    compute_concentration(plate, AssayConfig(conc_fn=counting_fn))

    assert calls == pytest.approx([0.1, 0.2, 0.3])
    np.testing.assert_allclose(plate.wells["A1"].concentration, [0.1, 0.2, 0.3])


def test_concentration_is_one_value_per_timepoint():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    compute_concentration(plate, tiered_config())
    assert plate.wells["A1"].concentration.shape == (2,)


def test_the_ladder_switches_wavelength_as_the_well_fills_up():
    absorbance = np.array([
        [1.00, 0.20, 0.025],   # 405 usable  -> 0.1 mM
        [3.50, 1.00, 0.125],   # 405 dead    -> 0.5 mM via 445
        [3.50, 3.50, 1.000],   # 445 dead    -> 4.0 mM via 470
    ])
    plate = make_plate(absorbance)
    compute_concentration(plate, tiered_config())
    np.testing.assert_allclose(plate.wells["A1"].concentration, [0.1, 0.5, 4.0])


def test_saturation_is_defined_by_the_conc_fn_returning_nan():
    absorbance = np.array([
        [1.00, 0.20, 0.025],
        [3.50, 3.50, 3.500],
    ])
    plate = make_plate(absorbance)
    compute_concentration(plate, tiered_config())
    well = plate.wells["A1"]
    assert np.isnan(well.concentration[1])
    assert well.stop_index == 1
    assert well.status == "saturated"


def test_unsaturated_wells_are_marked_good():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    compute_concentration(plate, tiered_config())
    assert plate.wells["A1"].stop_index is None
    assert plate.wells["A1"].status == "good"


def test_kinetics_fn_receives_time_and_concentration_only():
    seen = {}

    def spy(time, concentration):
        seen["time"] = time
        seen["conc"] = concentration
        return 1.23

    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    config = AssayConfig(conc_fn=concentration_equations.tiered_beer_lambert(RUNGS), kinetics_fn=spy)
    process_plate_data(plate, config)

    np.testing.assert_allclose(seen["time"], [0.0, 60.0])
    assert seen["conc"].shape == (2,)
    assert plate.wells["A1"].rate == pytest.approx(1.23)


def test_kinetics_fn_may_return_a_dict_of_metrics():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    config = AssayConfig(
        conc_fn=concentration_equations.tiered_beer_lambert(RUNGS),
        kinetics_fn=lambda t, c: {"rate": 5.0, "r_squared": 0.98, "intercept": 0.1},
    )
    process_plate_data(plate, config)
    well = plate.wells["A1"]
    assert well.rate == pytest.approx(5.0)
    assert well.r_squared == pytest.approx(0.98)
    assert well.intercept == pytest.approx(0.1)


def test_kinetics_fn_returning_none_leaves_the_rate_unset():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    config = AssayConfig(
        conc_fn=concentration_equations.tiered_beer_lambert(RUNGS),
        kinetics_fn=lambda t, c: None,
    )
    process_plate_data(plate, config)
    assert plate.wells["A1"].rate is None


def test_compute_kinetics_without_concentration_marks_an_error():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    compute_kinetics(plate, AssayConfig())
    assert plate.wells["A1"].status == "error"


def test_plate_config_is_propagated_to_wells():
    plate = make_plate(np.array([[0.5, 0.1, 0.02], [1.0, 0.2, 0.04]]))
    config = tiered_config()
    compute_concentration(plate, config)
    assert plate.wells["A1"].config is config
