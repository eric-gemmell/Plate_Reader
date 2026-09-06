import numpy as np
import pytest

from plate_reader import WellData, Spectrum


TIME = np.array([0.0, 30.0, 60.0])
WAVELENGTHS = np.array([405.0, 445.0, 470.0])
ABS = np.array([
    [0.50, 0.20, 0.10],
    [1.20, 0.35, 0.12],
    [2.40, 0.60, 0.15],
])


def make_well():
    return WellData(time=TIME.copy(), absorbance=ABS.copy(), wavelengths=WAVELENGTHS.copy())


# --- storage shape -----------------------------------------------------

def test_absorbance_is_two_dimensional():
    well = make_well()
    assert well.absorbance.ndim == 2
    assert well.absorbance.shape == (3, 3)


def test_one_dimensional_absorbance_is_promoted_to_a_single_column():
    well = WellData(
        time=TIME.copy(),
        absorbance=np.array([0.5, 1.2, 2.4]),
        wavelengths=np.array([405.0]),
    )
    assert well.absorbance.shape == (3, 1)


def test_wavelength_count_must_match_absorbance_columns():
    with pytest.raises(ValueError):
        WellData(time=TIME.copy(), absorbance=ABS.copy(), wavelengths=np.array([405.0, 445.0]))


def test_time_length_must_match_absorbance_rows():
    with pytest.raises(ValueError):
        WellData(time=np.array([0.0, 30.0]), absorbance=ABS.copy(), wavelengths=WAVELENGTHS.copy())


def test_absorbance_without_wavelengths_raises():
    with pytest.raises(ValueError):
        WellData(time=TIME.copy(), absorbance=ABS.copy())


def test_empty_well_data_is_allowed():
    well = WellData()
    assert well.absorbance.size == 0
    assert well.wavelengths.size == 0


def test_is_spectral_attribute_no_longer_exists():
    assert not hasattr(WellData(), "is_spectral")


# --- accessors ---------------------------------------------------------

def test_spectrum_at_returns_the_spectrum_for_one_timepoint():
    well = make_well()
    spec = well.spectrum_at(1)
    assert isinstance(spec, Spectrum)
    assert spec[405] == pytest.approx(1.20)
    assert spec[470] == pytest.approx(0.12)


def test_at_wavelength_returns_the_time_trace():
    well = make_well()
    np.testing.assert_allclose(well.at_wavelength(445), [0.20, 0.35, 0.60])


def test_at_wavelength_of_unmeasured_wavelength_raises():
    with pytest.raises(KeyError):
        make_well().at_wavelength(500)


# --- arithmetic --------------------------------------------------------

def test_absorbance_subtraction_is_elementwise():
    result = make_well() - make_well()
    assert result.absorbance.shape == (3, 3)
    np.testing.assert_allclose(result.absorbance, np.zeros((3, 3)))


def test_arithmetic_rejects_mismatched_wavelength_axes():
    other = WellData(
        time=TIME.copy(),
        absorbance=ABS[:, :2].copy(),
        wavelengths=np.array([405.0, 445.0]),
    )
    with pytest.raises(ValueError):
        make_well() - other


def test_scalar_multiplication_scales_every_wavelength():
    result = make_well() * 2.0
    np.testing.assert_allclose(result.absorbance, ABS * 2.0)


def test_scalar_arithmetic_preserves_the_wavelength_axis():
    result = make_well() * 2.0
    np.testing.assert_allclose(result.wavelengths, WAVELENGTHS)
