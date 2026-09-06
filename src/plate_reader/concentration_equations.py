"""Ready-made ``conc_fn`` implementations for :class:`AssayConfig`.

A ``conc_fn`` takes one :class:`~plate_reader.spectrum.Spectrum` (a single
well at a single timepoint) and returns a single concentration in mM, or NaN
if the reading cannot be trusted. Every threshold - absorbance cutoffs,
usable ranges - belongs inside the function, because what counts as reliable
depends on the instrument, the day and the experiment.

Writing your own is expected::

    def my_fn(spectrum):
        if spectrum[405] < 2.0:
            return (spectrum[405] - 0.09) / 10.6
        return (spectrum[470] - 0.09) / 0.27
"""
from __future__ import annotations

import math
from typing import Callable, Dict, Optional, Tuple

from .spectrum import Spectrum

# Reference volume the unit_absorption values are quoted at.
REFERENCE_VOLUME = 200.0

ConcFn = Callable[[Spectrum], float]


def beer_lambert(
    wavelength: float,
    blank: float,
    unit_absorption: float,
    volume: float = REFERENCE_VOLUME,
    cutoff: Optional[float] = None,
) -> ConcFn:
    """Single-wavelength Beer-Lambert.

    ``unit_absorption`` is absorbance per mmol/L at ``wavelength``. Readings at
    or above ``cutoff`` return NaN; pass ``cutoff=None`` to never reject one.
    """
    scale = REFERENCE_VOLUME / volume

    def fn(spectrum: Spectrum) -> float:
        absorbance = spectrum[wavelength]
        if cutoff is not None and absorbance >= cutoff:
            return math.nan
        return ((absorbance - blank) / unit_absorption) * scale

    return fn


def tiered_beer_lambert(
    rungs: Dict[float, Tuple[float, float]],
    cutoff: float = 2.0,
    volume: float = REFERENCE_VOLUME,
) -> ConcFn:
    """Beer-Lambert across a ladder of wavelengths, for extended dynamic range.

    ``rungs`` maps wavelength -> ``(blank, unit_absorption)``. The rungs are
    tried most sensitive first (largest ``unit_absorption``), and the first one
    reading below ``cutoff`` is used. Insertion order does not matter.

    This is what buys the extra range: the most sensitive wavelength saturates
    early, so once it does, a less sensitive one is still reading cleanly.
    Returns NaN when every rung is saturated.
    """
    if not rungs:
        raise ValueError("at least one rung is required")

    ladder = sorted(rungs.items(), key=lambda item: -item[1][1])
    scale = REFERENCE_VOLUME / volume

    def fn(spectrum: Spectrum) -> float:
        for wavelength, (blank, unit_absorption) in ladder:
            absorbance = spectrum[wavelength]
            if absorbance < cutoff:
                return ((absorbance - blank) / unit_absorption) * scale
        return math.nan

    return fn


# Fitted from the EGG_50 pNP standard curve (rows A-C, 5 mM to 0.005 mM in
# triplicate), using only readings below 2.0 absorbance. r^2 >= 0.9997 at every
# wavelength. Together these three rungs read 0.005-5 mM: 405 nm alone tops out
# around 0.18 mM.
#
#   wavelength: (blank, unit_absorption)
PNP_LADDER: Dict[float, Tuple[float, float]] = {
    405: (0.0938, 10.6252),
    445: (0.0860, 2.6085),
    470: (0.0875, 0.2709),
}
