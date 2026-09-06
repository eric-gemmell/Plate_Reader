import numpy as np
import pytest

from plate_reader import kinetics_equations


TIME = np.array([0.0, 60.0, 120.0, 180.0])
CONC = np.array([0.0, 1.0, 2.0, 3.0])  # 1 mM per 60 s


def rate_of(result):
    return result["rate"] if isinstance(result, dict) else float(result)


def test_linear_enzyme_units_reproduces_the_historic_conversion():
    fn = kinetics_equations.linear_enzyme_units(volume=200.0)
    slope = 1.0 / 60.0  # mM per second
    expected = slope * 60 * 1000 * 200.0 * 1e-6
    assert rate_of(fn(TIME, CONC)) == pytest.approx(expected)


def test_linear_enzyme_units_scales_with_volume():
    half = kinetics_equations.linear_enzyme_units(volume=100.0)
    full = kinetics_equations.linear_enzyme_units(volume=200.0)
    assert rate_of(half(TIME, CONC)) == pytest.approx(rate_of(full(TIME, CONC)) / 2)


def test_linear_fit_reports_quality_metrics():
    result = kinetics_equations.linear_enzyme_units()(TIME, CONC)
    assert isinstance(result, dict)
    assert result["r_squared"] == pytest.approx(1.0)
    assert result["intercept"] == pytest.approx(0.0, abs=1e-9)


def test_nan_concentrations_are_excluded_from_the_fit():
    conc = CONC.copy()
    conc[-1] = np.nan
    clean = kinetics_equations.linear_enzyme_units()(TIME[:-1], CONC[:-1])
    with_nan = kinetics_equations.linear_enzyme_units()(TIME, conc)
    assert rate_of(with_nan) == pytest.approx(rate_of(clean))


def test_too_few_usable_points_returns_none():
    conc = np.array([0.0, np.nan, np.nan, np.nan])
    assert kinetics_equations.linear_enzyme_units()(TIME, conc) is None


def test_negative_slopes_are_preserved():
    result = kinetics_equations.linear_enzyme_units()(TIME, -CONC)
    assert rate_of(result) < 0


def test_molar_per_second_is_available_as_an_alternative():
    result = kinetics_equations.linear_molar_per_second()(TIME, CONC)
    assert rate_of(result) == pytest.approx(1e-3 / 60.0)
