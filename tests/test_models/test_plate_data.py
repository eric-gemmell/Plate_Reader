"""Tests for PlateData arithmetic.

PlateData is a named collection of wells (``WellID -> WellData``). Arithmetic
delegates to the underlying WellData objects item-wise, so the actual maths is
already covered by ``test_well_data``. These tests focus on what is unique to
the *collection*:

* delegation -- each well is transformed by the matching WellData operation;
* well-ID alignment -- two plates must have exactly the same set of well IDs,
  otherwise ValueError; any error raised inside a well propagates;
* result metadata -- the result keeps the *left* operand's ``plate_name`` and
  ``config``;
* new-object semantics -- a new PlateData containing new WellData objects is
  returned, mutating neither operand.

``*`` / ``/`` between two PlateData objects is not supported.
All arithmetic is over binary-exact values, so results use ``==``.
"""

import numpy as np
import pytest

import plate_reader as pr

WAVELENGTH = np.array([405.0])


def make_well(absorbance, time=None, config=None):
    absorbance = np.asarray(absorbance, dtype=float)
    if time is None:
        time = np.arange(len(absorbance), dtype=float)
    return pr.WellData(
        time=np.asarray(time, dtype=float),
        absorbance=absorbance,
        wavelengths=WAVELENGTH.copy(),
        config=config,
    )


def make_kinetics_well(rate, config=None, absorbance=(1.0, 2.0, 3.0)):
    well = make_well(absorbance, config=config)
    well.rate = rate
    well.slope = rate
    return well


def make_plate(wells, name="plate", config=None):
    plate = pr.PlateData(plate_name=name, config=config)
    for well_id, well in wells.items():
        plate.add_well_data(well_id, well)
    return plate


# =========================================================================
# Absorbance mode: PlateData +/- PlateData delegates per well
# =========================================================================

def test_subtract_plates_delegates_per_well():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0]), "A2": make_well([4.0, 4.0, 4.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5]), "A2": make_well([1.0, 2.0, 3.0])})

    result = a - b

    assert isinstance(result, pr.PlateData)
    assert result.wells["A1"].absorbance.ravel().tolist() == [0.5, 1.5, 2.5]
    assert result.wells["A2"].absorbance.ravel().tolist() == [3.0, 2.0, 1.0]


def test_add_plates_delegates_per_well():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5])})

    result = a + b

    assert result.wells["A1"].absorbance.ravel().tolist() == [1.5, 2.5, 3.5]


def test_subtract_kinetics_plates_delegates_rates():
    a = make_plate({"A1": make_kinetics_well(0.75), "A2": make_kinetics_well(1.0)})
    b = make_plate({"A1": make_kinetics_well(0.25), "A2": make_kinetics_well(0.5)})

    result = a - b

    assert result.wells["A1"].rate == 0.5
    assert result.wells["A2"].rate == 0.5


# =========================================================================
# New-object semantics
# =========================================================================

def test_subtract_returns_new_plate_with_new_wells():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5])})

    result = a - b

    assert result is not a
    assert result is not b
    assert result.wells["A1"] is not a.wells["A1"]
    assert result.wells["A1"] is not b.wells["A1"]


def test_subtract_does_not_mutate_operands():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5])})

    a - b

    assert a.wells["A1"].absorbance.ravel().tolist() == [1.0, 2.0, 3.0]
    assert b.wells["A1"].absorbance.ravel().tolist() == [0.5, 0.5, 0.5]


# =========================================================================
# Result metadata: left operand's name and config
# =========================================================================

def test_subtract_keeps_left_name_and_config():
    config = pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0))
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])}, name="reaction", config=config)
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5])}, name="hydrolysis",
                   config=config)

    result = a - b

    assert result.plate_name == "reaction"
    assert result.config is a.config


# =========================================================================
# Well-ID alignment and error propagation
# =========================================================================

def test_subtract_mismatched_well_ids_raises():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0]), "A2": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5]), "B5": make_well([0.5, 0.5, 0.5])})

    with pytest.raises(ValueError):
        a - b


def test_subtract_different_well_count_raises():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0]), "A2": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5])})

    with pytest.raises(ValueError):
        a - b


def test_subtract_propagates_mixed_mode_well_error():
    # same well IDs, but A1 is absorbance-mode on the left and kinetics-mode
    # on the right -> the inner WellData op raises and it must propagate.
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_kinetics_well(0.75)})

    with pytest.raises(ValueError):
        a - b


def test_subtract_propagates_time_mismatch_well_error():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0], time=[0.0, 15.0, 30.0])})
    b = make_plate({"A1": make_well([0.5, 0.5, 0.5], time=[0.0, 15.0, 45.0])})

    with pytest.raises(ValueError):
        a - b


# =========================================================================
# Scalar operations delegate per well
# =========================================================================

def test_scalar_multiply_plate():
    plate = make_plate({"A1": make_well([1.0, 2.0, 3.0]), "A2": make_well([2.0, 2.0, 2.0])})

    result = plate * 2.0

    assert result.wells["A1"].absorbance.ravel().tolist() == [2.0, 4.0, 6.0]
    assert result.wells["A2"].absorbance.ravel().tolist() == [4.0, 4.0, 4.0]


def test_scalar_add_plate():
    plate = make_plate({"A1": make_well([1.0, 2.0, 3.0])})

    result = plate + 1.0

    assert result.wells["A1"].absorbance.ravel().tolist() == [2.0, 3.0, 4.0]


def test_scalar_divide_plate():
    plate = make_plate({"A1": make_well([2.0, 4.0, 6.0])})

    result = plate / 2.0

    assert result.wells["A1"].absorbance.ravel().tolist() == [1.0, 2.0, 3.0]


def test_reflected_scalar_multiply_plate():
    plate = make_plate({"A1": make_well([1.0, 2.0, 3.0])})

    result = 2.0 * plate

    assert result.wells["A1"].absorbance.ravel().tolist() == [2.0, 4.0, 6.0]


def test_scalar_op_keeps_left_name_and_config():
    config = pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0))
    plate = make_plate({"A1": make_well([1.0, 2.0, 3.0])}, name="reaction", config=config)

    result = plate * 2.0

    assert result.plate_name == "reaction"
    assert result.config is config


def test_scalar_multiply_kinetics_plate():
    plate = make_plate({"A1": make_kinetics_well(0.5)})

    result = plate * 2.0

    assert result.wells["A1"].rate == 1.0


# =========================================================================
# PlateData * / / PlateData not supported
# =========================================================================

def test_multiply_two_plates_raises():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([1.0, 2.0, 3.0])})

    with pytest.raises(TypeError):
        a * b


def test_divide_two_plates_raises():
    a = make_plate({"A1": make_well([1.0, 2.0, 3.0])})
    b = make_plate({"A1": make_well([1.0, 2.0, 3.0])})

    with pytest.raises(TypeError):
        a / b
