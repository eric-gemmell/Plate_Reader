import numpy as np
import pytest

from plate_reader import Spectrum


def make_spectrum():
    return Spectrum(
        wavelengths=np.array([405.0, 445.0, 470.0]),
        values=np.array([1.5, 0.4, 0.09]),
    )


def test_lookup_by_wavelength():
    spec = make_spectrum()
    assert spec[405] == pytest.approx(1.5)
    assert spec[445] == pytest.approx(0.4)
    assert spec[470] == pytest.approx(0.09)


def test_lookup_accepts_float_wavelength():
    spec = make_spectrum()
    assert spec[405.0] == pytest.approx(1.5)


def test_lookup_of_unmeasured_wavelength_raises():
    spec = make_spectrum()
    with pytest.raises(KeyError):
        spec[500]


def test_length_is_number_of_wavelengths():
    assert len(make_spectrum()) == 3


def test_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        Spectrum(wavelengths=np.array([405.0, 445.0]), values=np.array([1.0]))


def test_wavelengths_and_values_are_exposed_as_arrays():
    spec = make_spectrum()
    assert isinstance(spec.wavelengths, np.ndarray)
    assert isinstance(spec.values, np.ndarray)
    np.testing.assert_allclose(spec.wavelengths, [405.0, 445.0, 470.0])


def test_single_wavelength_spectrum():
    spec = Spectrum(wavelengths=np.array([405.0]), values=np.array([0.5]))
    assert len(spec) == 1
    assert spec[405] == pytest.approx(0.5)
