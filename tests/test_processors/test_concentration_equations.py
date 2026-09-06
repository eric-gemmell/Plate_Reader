import numpy as np
import pytest

from plate_reader import Spectrum, concentration_equations


def spec(**by_wavelength):
    wl = np.array(sorted(float(w) for w in by_wavelength))
    vals = np.array([by_wavelength[str(int(w))] for w in wl])
    return Spectrum(wl, vals)


# --- single-wavelength Beer-Lambert -----------------------------------

def test_beer_lambert_matches_the_historic_formula():
    fn = concentration_equations.beer_lambert(405, blank=0.042, unit_absorption=10.801)
    absorbance = 1.5
    expected = (absorbance - 0.042) / 10.801
    assert fn(spec(**{"405": absorbance})) == pytest.approx(expected)


def test_beer_lambert_scales_by_volume():
    fn = concentration_equations.beer_lambert(405, blank=0.0, unit_absorption=1.0, volume=100.0)
    assert fn(spec(**{"405": 1.0})) == pytest.approx(2.0)


def test_beer_lambert_returns_nan_above_its_cutoff():
    fn = concentration_equations.beer_lambert(405, blank=0.0, unit_absorption=1.0, cutoff=2.0)
    assert np.isnan(fn(spec(**{"405": 2.5})))
    assert not np.isnan(fn(spec(**{"405": 1.9})))


def test_beer_lambert_without_a_cutoff_never_returns_nan():
    fn = concentration_equations.beer_lambert(405, blank=0.0, unit_absorption=1.0)
    assert fn(spec(**{"405": 99.0})) == pytest.approx(99.0)


# --- tiered ladder ------------------------------------------------------

RUNGS = {405: (0.0938, 10.6252), 445: (0.0860, 2.6085), 470: (0.0875, 0.2709)}


def test_tiered_uses_the_most_sensitive_rung_when_it_is_below_cutoff():
    fn = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    s = spec(**{"405": 1.0, "445": 0.3, "470": 0.1})
    assert fn(s) == pytest.approx((1.0 - 0.0938) / 10.6252)


def test_tiered_steps_to_the_middle_rung_when_the_first_saturates():
    fn = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    s = spec(**{"405": 3.5, "445": 0.5, "470": 0.1})
    assert fn(s) == pytest.approx((0.5 - 0.0860) / 2.6085)


def test_tiered_steps_to_the_last_rung_when_the_first_two_saturate():
    fn = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    s = spec(**{"405": 3.5, "445": 3.5, "470": 1.0})
    assert fn(s) == pytest.approx((1.0 - 0.0875) / 0.2709)


def test_tiered_returns_nan_when_every_rung_saturates():
    fn = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    assert np.isnan(fn(spec(**{"405": 3.5, "445": 3.5, "470": 3.5})))


def test_rungs_are_walked_most_sensitive_first_regardless_of_dict_order():
    shuffled = {470: RUNGS[470], 405: RUNGS[405], 445: RUNGS[445]}
    fn = concentration_equations.tiered_beer_lambert(shuffled, cutoff=2.0)
    s = spec(**{"405": 1.0, "445": 0.3, "470": 0.1})
    assert fn(s) == pytest.approx((1.0 - 0.0938) / 10.6252)


def test_cutoff_is_a_parameter_of_the_function_not_a_global():
    strict = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=0.5)
    lenient = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=3.0)
    s = spec(**{"405": 1.0, "445": 0.3, "470": 0.1})
    assert strict(s) == pytest.approx((0.3 - 0.0860) / 2.6085)
    assert lenient(s) == pytest.approx((1.0 - 0.0938) / 10.6252)


def test_tiered_requires_every_rung_wavelength_to_be_measured():
    fn = concentration_equations.tiered_beer_lambert(RUNGS, cutoff=2.0)
    with pytest.raises(KeyError):
        fn(spec(**{"405": 3.5}))


def test_pnp_ladder_constant_is_exported_and_covers_five_millimolar():
    fn = concentration_equations.tiered_beer_lambert(
        concentration_equations.PNP_LADDER, cutoff=2.0
    )
    blank, eps = concentration_equations.PNP_LADDER[470]
    s = spec(**{"405": 3.5, "445": 3.5, "470": blank + 5.0 * eps})
    assert fn(s) == pytest.approx(5.0, rel=1e-6)


# --- arbitrary user functions ------------------------------------------

def test_a_user_function_may_be_nonlinear():
    fn = lambda s: s[405] ** 2
    assert fn(spec(**{"405": 3.0})) == pytest.approx(9.0)
