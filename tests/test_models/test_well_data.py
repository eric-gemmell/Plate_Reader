"""Tests for WellData arithmetic.

WellData supports ``+`` / ``-`` between two wells and ``+`` / ``-`` / ``*`` /
``/`` with a scalar. The behaviour depends on the *mode* of the operands,
decided by whether kinetics have been computed (``rate is not None``):

* **Absorbance mode** (no rate): operate element-wise on ``absorbance``.
  Both wells must share the same config, the same array size, and exactly
  the same ``time`` values; ``time`` and ``config`` are carried through.
* **Kinetics mode** (rate set): operate on ``rate``. Absorbance, time and
  config are *not* transferred -- the result is a bare WellData carrying
  only the resulting rate.

Mixing modes (one well has kinetics, the other does not) is an error.
``*`` and ``/`` between two WellData objects are not supported.

Every operation returns a *new* WellData and never mutates its operands.
All arithmetic here is over binary-exact values, so results are compared
with ``==`` rather than approximate matchers.
"""

import numpy as np
import pytest

import plate_reader as pr

WAVELENGTH = np.array([405.0])


def make_well(absorbance, time=None, config=None):
    """Build a raw (absorbance-mode) WellData."""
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
    """Build a kinetics-mode WellData (rate set)."""
    well = make_well(absorbance, config=config)
    well.rate = rate
    well.slope = rate
    return well


# =========================================================================
# Absorbance mode: WellData +/- WellData
# =========================================================================

def test_subtract_absorbance_no_config():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5, 0.5])

    result = a - b

    assert isinstance(result, pr.WellData)
    assert result.absorbance.ravel().tolist() == [0.5, 1.5, 2.5]


def test_add_absorbance_no_config():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5, 0.5])

    result = a + b

    assert result.absorbance.ravel().tolist() == [1.5, 2.5, 3.5]


def test_subtract_preserves_time():
    a = make_well([1.0, 2.0, 3.0], time=[0.0, 15.0, 30.0])
    b = make_well([0.5, 0.5, 0.5], time=[0.0, 15.0, 30.0])

    result = a - b

    assert result.time.tolist() == [0.0, 15.0, 30.0]


def test_subtract_leaves_kinetics_unset():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5, 0.5])

    result = a - b

    assert result.rate is None
    assert result.slope is None
    assert result.intercept is None
    assert result.r_squared is None
    assert result.concentration is None


def test_subtract_returns_new_object_without_mutating_operands():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5, 0.5])

    result = a - b

    assert result is not a
    assert result is not b
    assert a.absorbance.ravel().tolist() == [1.0, 2.0, 3.0]
    assert b.absorbance.ravel().tolist() == [0.5, 0.5, 0.5]


def test_subtract_preserves_shared_config():
    config = pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0))
    a = make_well([1.0, 2.0, 3.0], config=config)
    b = make_well([0.5, 0.5, 0.5], config=config)

    result = a - b

    assert result.config is config


def test_subtract_requires_the_same_config_object():
    """Configs now hold functions, so they compare by identity.

    Two AssayConfigs built from identical arguments hold *different* closure
    objects and are not interchangeable; wells to be combined must share one
    config object.
    """
    config = pr.AssayConfig(
        kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)
    )
    a = make_well([1.0, 2.0, 3.0], config=config)
    b = make_well([0.5, 0.5, 0.5], config=config)

    assert (a - b).absorbance.ravel().tolist() == [0.5, 1.5, 2.5]

    equivalent = pr.AssayConfig(
        kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)
    )
    with pytest.raises(ValueError):
        a - make_well([0.5, 0.5, 0.5], config=equivalent)


def test_subtract_mismatched_config_raises():
    a = make_well([1.0, 2.0, 3.0], config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)))
    b = make_well([0.5, 0.5, 0.5], config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=200.0)))

    with pytest.raises(ValueError):
        a - b


def test_subtract_mismatched_size_raises():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5])

    with pytest.raises(ValueError):
        a - b


def test_add_mismatched_size_raises():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([0.5, 0.5])

    with pytest.raises(ValueError):
        a + b


def test_subtract_mismatched_time_values_raises():
    # same length, different time points -> not aligned, cannot subtract
    a = make_well([1.0, 2.0, 3.0], time=[0.0, 15.0, 30.0])
    b = make_well([0.5, 0.5, 0.5], time=[0.0, 15.0, 45.0])

    with pytest.raises(ValueError):
        a - b


def test_add_mismatched_time_values_raises():
    a = make_well([1.0, 2.0, 3.0], time=[0.0, 15.0, 30.0])
    b = make_well([0.5, 0.5, 0.5], time=[0.0, 15.0, 45.0])

    with pytest.raises(ValueError):
        a + b


# =========================================================================
# Kinetics mode: WellData +/- WellData
# =========================================================================

def test_subtract_kinetics_rates():
    a = make_kinetics_well(0.75)
    b = make_kinetics_well(0.25)

    result = a - b

    assert result.rate == 0.5
    assert result.slope == 0.5


def test_add_kinetics_rates():
    a = make_kinetics_well(0.75)
    b = make_kinetics_well(0.25)

    result = a + b

    assert result.rate == 1.0
    assert result.slope == 1.0


def test_kinetics_subtraction_returns_new_object_without_mutating_operands():
    a = make_kinetics_well(0.75)
    b = make_kinetics_well(0.25)

    result = a - b

    assert result is not a
    assert result is not b
    assert a.rate == 0.75
    assert b.rate == 0.25


def test_kinetics_subtraction_drops_absorbance_time_and_config():
    a = make_kinetics_well(0.75, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)), absorbance=[1.0, 2.0, 3.0])
    b = make_kinetics_well(0.25, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=200.0)), absorbance=[4.0, 5.0, 6.0])

    result = a - b

    assert result.config is None
    assert result.absorbance.size == 0
    assert result.time.size == 0


def test_kinetics_subtraction_allows_differing_configs():
    a = make_kinetics_well(0.75, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)))
    b = make_kinetics_well(0.25, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=200.0)))

    result = a - b  # no config check in kinetics mode

    assert result.rate == 0.5


# =========================================================================
# Mixed mode is an error
# =========================================================================

def test_subtract_kinetics_minus_absorbance_raises():
    a = make_kinetics_well(0.75)
    b = make_well([0.5, 0.5, 0.5])

    with pytest.raises(ValueError):
        a - b


def test_subtract_absorbance_minus_kinetics_raises():
    a = make_well([0.5, 0.5, 0.5])
    b = make_kinetics_well(0.75)

    with pytest.raises(ValueError):
        a - b


def test_add_kinetics_plus_absorbance_raises():
    a = make_kinetics_well(0.75)
    b = make_well([0.5, 0.5, 0.5])

    with pytest.raises(ValueError):
        a + b


# =========================================================================
# Scalar operations: absorbance mode
# =========================================================================

def test_scalar_add_absorbance():
    w = make_well([1.0, 2.0, 3.0])

    result = w + 1.0

    assert result.absorbance.ravel().tolist() == [2.0, 3.0, 4.0]


def test_scalar_subtract_absorbance():
    w = make_well([1.0, 2.0, 3.0])

    result = w - 1.0

    assert result.absorbance.ravel().tolist() == [0.0, 1.0, 2.0]


def test_scalar_multiply_absorbance():
    w = make_well([1.0, 2.0, 3.0])

    result = w * 2.0

    assert result.absorbance.ravel().tolist() == [2.0, 4.0, 6.0]


def test_scalar_divide_absorbance():
    w = make_well([2.0, 4.0, 6.0])

    result = w / 2.0

    assert result.absorbance.ravel().tolist() == [1.0, 2.0, 3.0]


def test_reflected_scalar_multiply_absorbance():
    w = make_well([1.0, 2.0, 3.0])

    result = 2.0 * w

    assert result.absorbance.ravel().tolist() == [2.0, 4.0, 6.0]


def test_reflected_scalar_add_absorbance():
    w = make_well([1.0, 2.0, 3.0])

    result = 1.0 + w

    assert result.absorbance.ravel().tolist() == [2.0, 3.0, 4.0]


def test_scalar_op_returns_new_object_without_mutating_operand():
    w = make_well([1.0, 2.0, 3.0])

    result = w * 2.0

    assert result is not w
    assert w.absorbance.ravel().tolist() == [1.0, 2.0, 3.0]


def test_scalar_op_preserves_config_and_time_in_absorbance_mode():
    config = pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0))
    w = make_well([1.0, 2.0, 3.0], time=[0.0, 15.0, 30.0], config=config)

    result = w * 2.0

    assert result.config is config
    assert result.time.tolist() == [0.0, 15.0, 30.0]
    assert result.rate is None


# =========================================================================
# Scalar operations: kinetics mode
# =========================================================================

def test_scalar_multiply_kinetics_rate():
    w = make_kinetics_well(0.5, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)))

    result = w * 2.0

    assert result.rate == 1.0
    assert result.slope == 1.0


def test_scalar_divide_kinetics_rate():
    w = make_kinetics_well(1.0)

    result = w / 4.0

    assert result.rate == 0.25


def test_scalar_add_kinetics_rate():
    w = make_kinetics_well(0.5)

    result = w + 0.5

    assert result.rate == 1.0


def test_scalar_op_drops_absorbance_time_and_config_in_kinetics_mode():
    w = make_kinetics_well(0.5, config=pr.AssayConfig(kinetics_fn=pr.kinetics_equations.linear_enzyme_units(volume=150.0)), absorbance=[1.0, 2.0, 3.0])

    result = w * 2.0

    assert result.config is None
    assert result.absorbance.size == 0
    assert result.time.size == 0


# =========================================================================
# WellData * / / WellData not supported
# =========================================================================

def test_multiply_two_wells_raises():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([1.0, 2.0, 3.0])

    with pytest.raises(TypeError):
        a * b


def test_divide_two_wells_raises():
    a = make_well([1.0, 2.0, 3.0])
    b = make_well([1.0, 2.0, 3.0])

    with pytest.raises(TypeError):
        a / b


def test_multiply_two_kinetics_wells_raises():
    a = make_kinetics_well(0.75)
    b = make_kinetics_well(0.25)

    with pytest.raises(TypeError):
        a * b
