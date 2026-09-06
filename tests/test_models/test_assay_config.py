import numpy as np
import pytest

from plate_reader import AssayConfig, Spectrum, concentration_equations, kinetics_equations


def test_default_config_supplies_both_functions():
    config = AssayConfig()
    assert callable(config.conc_fn)
    assert callable(config.kinetics_fn)


def test_functions_can_be_overridden():
    config = AssayConfig(conc_fn=lambda spec: 42.0, kinetics_fn=lambda t, c: 7.0)
    assert config.conc_fn(Spectrum(np.array([405.0]), np.array([1.0]))) == 42.0
    assert config.kinetics_fn(np.array([0.0, 1.0]), np.array([0.0, 1.0])) == 7.0


def test_default_conc_fn_is_beer_lambert_at_405():
    config = AssayConfig()
    spec = Spectrum(np.array([405.0]), np.array([0.042 + 10.801]))
    assert config.conc_fn(spec) == pytest.approx(1.0, rel=1e-6)


def test_default_kinetics_fn_reports_standard_enzyme_units():
    config = AssayConfig()
    time = np.array([0.0, 60.0, 120.0])
    conc = np.array([0.0, 1.0, 2.0])  # 1 mM per 60 s
    expected = kinetics_equations.linear_enzyme_units()(time, conc)
    result = config.kinetics_fn(time, conc)
    assert _rate_of(result) == pytest.approx(_rate_of(expected))


def _rate_of(result):
    return result["rate"] if isinstance(result, dict) else float(result)


# --- the clean break ---------------------------------------------------

@pytest.mark.parametrize("field", ["blank_absorption", "unit_absorption", "absorption_cutoff", "volume"])
def test_removed_fields_are_gone(field):
    assert not hasattr(AssayConfig(), field)
    with pytest.raises(TypeError):
        AssayConfig(**{field: 1.0})
