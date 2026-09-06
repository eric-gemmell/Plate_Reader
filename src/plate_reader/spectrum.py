"""A single absorbance spectrum, indexed by wavelength."""
from __future__ import annotations

from typing import Dict, Mapping, Optional

import numpy as np
from numpy.typing import NDArray

# Wavelengths are matched to this many decimal places, so that ``spec[405]``,
# ``spec[405.0]`` and a stored value of 405.000001 all agree.
_ROUND = 6


def build_index(wavelengths: NDArray[np.float64]) -> Dict[float, int]:
    """Map each wavelength to its column position.

    Built once per well and shared by every spectrum taken from it.
    """
    return {round(float(w), _ROUND): i for i, w in enumerate(wavelengths)}


class Spectrum:
    """Absorbance at each measured wavelength, for one well at one timepoint.

    Looks like a mapping from wavelength to absorbance::

        spectrum[405]   # -> 1.42

    but stores the wavelengths and values as arrays, so ``.values`` stays
    available for vectorised work and no per-spectrum dict is allocated.
    """

    __slots__ = ("_wavelengths", "_values", "_index")

    def __init__(
        self,
        wavelengths,
        values,
        index: Optional[Mapping[float, int]] = None,
    ) -> None:
        self._wavelengths = np.asarray(wavelengths, dtype=np.float64)
        self._values = np.asarray(values, dtype=np.float64)

        if self._wavelengths.shape != self._values.shape:
            raise ValueError(
                f"wavelengths and values must have the same shape, got "
                f"{self._wavelengths.shape} and {self._values.shape}"
            )

        self._index = index

    @property
    def wavelengths(self) -> NDArray[np.float64]:
        return self._wavelengths

    @property
    def values(self) -> NDArray[np.float64]:
        return self._values

    def __getitem__(self, wavelength: float) -> float:
        if self._index is None:
            self._index = build_index(self._wavelengths)

        key = round(float(wavelength), _ROUND)
        try:
            position = self._index[key]
        except KeyError:
            raise KeyError(
                f"wavelength {wavelength} nm was not measured; "
                f"available: {self._wavelengths.tolist()}"
            ) from None
        return float(self._values[position])

    def __contains__(self, wavelength: float) -> bool:
        if self._index is None:
            self._index = build_index(self._wavelengths)
        return round(float(wavelength), _ROUND) in self._index

    def __len__(self) -> int:
        return len(self._wavelengths)

    def __repr__(self) -> str:
        if len(self) == 0:
            return "Spectrum(empty)"
        return (
            f"Spectrum({self._wavelengths[0]:g}-{self._wavelengths[-1]:g} nm, "
            f"n={len(self)})"
        )
