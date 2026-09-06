"""Ready-made ``kinetics_fn`` implementations for :class:`AssayConfig`.

A ``kinetics_fn`` takes the time and concentration traces for one well and
returns the value to store: either a single number (the rate) or a dict of
fields to set on the ``WellData`` (``rate``, ``slope``, ``intercept``,
``r_squared``, ...). Return ``None`` when the well cannot be fitted.

The fit itself belongs to the function, so a non-linear progress curve or a
negative rate is just a different function::

    def my_fn(time, concentration):
        popt, _ = curve_fit(michaelis_menten, time, concentration)
        return popt[0]
"""
from __future__ import annotations

from typing import Any, Callable, Dict, Optional

import numpy as np
from scipy.stats import linregress

from .concentration_equations import REFERENCE_VOLUME

KineticsFn = Callable[[np.ndarray, np.ndarray], Any]


def _linear_fit(time, concentration, min_points: int = 2):
    """Least-squares line through the finite points, or None if too few."""
    t = np.asarray(time, dtype=np.float64)
    c = np.asarray(concentration, dtype=np.float64)

    usable = np.isfinite(t) & np.isfinite(c)
    t, c = t[usable], c[usable]

    if len(t) < min_points:
        return None
    return linregress(t, c)


def linear_enzyme_units(
    volume: float = REFERENCE_VOLUME,
    min_points: int = 2,
) -> KineticsFn:
    """Straight-line fit reported in standard enzyme units (umol/min).

    Concentrations are in mM and time in seconds, so the slope in mM/s becomes
    umol/min via ``x 60 x 1000 x volume x 1e-6``. This is the package default.
    """

    def fn(time, concentration) -> Optional[Dict[str, float]]:
        fit = _linear_fit(time, concentration, min_points)
        if fit is None:
            return None
        return {
            "rate": float(fit.slope * 60 * 1000 * volume * 1e-6),
            "slope": float(fit.slope),
            "intercept": float(fit.intercept),
            "r_squared": float(fit.rvalue ** 2),
        }

    return fn


def linear_molar_per_second(min_points: int = 2) -> KineticsFn:
    """Straight-line fit reported in mol/L/s, independent of well volume."""

    def fn(time, concentration) -> Optional[Dict[str, float]]:
        fit = _linear_fit(time, concentration, min_points)
        if fit is None:
            return None
        return {
            "rate": float(fit.slope * 1e-3),
            "slope": float(fit.slope),
            "intercept": float(fit.intercept),
            "r_squared": float(fit.rvalue ** 2),
        }

    return fn
