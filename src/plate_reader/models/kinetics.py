
import numbers
import operator
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional
import numpy as np
from numpy.typing import NDArray

from .plate import WellID
from ..spectrum import Spectrum, build_index
from .. import concentration_equations, kinetics_equations

# Module-level singletons so that two default AssayConfigs compare equal.
DEFAULT_CONC_FN = concentration_equations.beer_lambert(
    wavelength=405, blank=0.042, unit_absorption=10.801
)
DEFAULT_KINETICS_FN = kinetics_equations.linear_enzyme_units()


@dataclass
class AssayConfig:
    """How to turn absorbance into concentration, and concentration into a rate.

    Both are plain functions, so anything the assay needs - the wavelengths to
    read, absorbance cutoffs, well volume, the shape of the fit - lives inside
    them rather than in this object::

        AssayConfig(
            conc_fn=concentration_equations.tiered_beer_lambert(
                concentration_equations.PNP_LADDER, cutoff=2.0
            ),
        )
    """

    #: Spectrum (one well, one timepoint) -> concentration in mM, or NaN.
    conc_fn: Callable[[Spectrum], float] = DEFAULT_CONC_FN
    #: (time, concentration) -> rate, or a dict of fields, or None.
    kinetics_fn: Callable[[NDArray, NDArray], Any] = DEFAULT_KINETICS_FN


@dataclass
class WellData:
    # Raw time-series data. ``absorbance`` is always 2-D, (n_times,
    # n_wavelengths), with ``wavelengths`` naming its columns - a
    # single-wavelength read is simply one column.
    time: NDArray[np.float64] = field(default_factory=lambda: np.array([]))
    absorbance: NDArray[np.float64] = field(default_factory=lambda: np.array([]))
    wavelengths: NDArray[np.float64] = field(default_factory=lambda: np.array([]))

    # Assay configuration (populated from PlateData when added to a plate)
    config: Optional[AssayConfig] = None

    # Computed concentration data
    concentration: Optional[NDArray[np.float64]] = None

    # Kinetic parameters from linear regression
    rate: Optional[float] = None  # Slope of linear region (activity)
    slope: Optional[float] = None  # Same as rate, kept for compatibility
    intercept: Optional[float] = None
    r_squared: Optional[float] = None

    # Analysis metadata
    stop_index: Optional[int] = None  # Index where saturation begins
    status: str = "unknown"  # 'good', 'saturated', 'error', etc.

    def __post_init__(self):
        """Coerce the arrays and check the two axes agree."""
        self.time = np.asarray(self.time, dtype=np.float64)
        self.wavelengths = np.asarray(self.wavelengths, dtype=np.float64)
        absorbance = np.asarray(self.absorbance, dtype=np.float64)

        if absorbance.size == 0:
            absorbance = np.empty((0, 0), dtype=np.float64)
        elif absorbance.ndim == 1:
            # A single-wavelength trace: promote to one column.
            absorbance = absorbance.reshape(-1, 1)
        elif absorbance.ndim != 2:
            raise ValueError(
                f"absorbance must be 1- or 2-dimensional, got {absorbance.ndim}"
            )
        self.absorbance = absorbance

        if absorbance.size == 0:
            self._index = None
            return

        if self.wavelengths.size == 0:
            raise ValueError(
                "wavelengths must be supplied alongside absorbance data "
                f"(absorbance has {absorbance.shape[1]} column(s))"
            )
        if absorbance.shape[1] != self.wavelengths.size:
            raise ValueError(
                f"absorbance has {absorbance.shape[1]} wavelength column(s) "
                f"but {self.wavelengths.size} wavelength(s) were given"
            )
        if self.time.size and absorbance.shape[0] != self.time.size:
            raise ValueError(
                f"absorbance has {absorbance.shape[0]} timepoint(s) "
                f"but {self.time.size} time value(s) were given"
            )

        self._index = build_index(self.wavelengths)

    def spectrum_at(self, index: int) -> Spectrum:
        """The spectrum measured at timepoint ``index``."""
        return Spectrum(self.wavelengths, self.absorbance[index], index=self._index)

    def at_wavelength(self, wavelength: float) -> NDArray[np.float64]:
        """The absorbance trace over time at a single wavelength."""
        if self._index is None:
            raise KeyError("this well has no absorbance data")
        key = round(float(wavelength), 6)
        if key not in self._index:
            raise KeyError(
                f"wavelength {wavelength} nm was not measured; "
                f"available: {self.wavelengths.tolist()}"
            )
        return self.absorbance[:, self._index[key]]

    @property
    def has_concentration(self) -> bool:
        """Check if concentration data has been computed."""
        return self.concentration is not None

    @property
    def has_kinetics(self) -> bool:
        """Check if kinetic parameters have been computed."""
        return self.rate is not None

    @property
    def is_saturated(self) -> bool:
        """Check if this well shows saturation."""
        return self.stop_index is not None

    # --- Arithmetic -------------------------------------------------------
    #
    # The operand mode is decided by whether kinetics have been computed
    # (``has_kinetics``):
    #
    # * Absorbance mode (no rate): operate element-wise on ``absorbance``.
    #   Two wells must share the same config, array size and time points;
    #   ``time`` and ``config`` are carried through.
    # * Kinetics mode (rate set): operate on ``rate``; absorbance, time and
    #   config are dropped (the result is a bare WellData carrying the rate).
    #
    # ``+`` / ``-`` work between two wells or with a scalar; ``*`` / ``/``
    # work only with a scalar. Every operation returns a new WellData.

    def _combine(self, other: "WellData", op) -> "WellData":
        if self.has_kinetics != other.has_kinetics:
            raise ValueError(
                "cannot combine a well with kinetics and one without"
            )

        if self.has_kinetics:
            new_rate = op(self.rate, other.rate)
            result = WellData()
            result.rate = new_rate
            result.slope = new_rate
            return result

        if self.config != other.config:
            raise ValueError("cannot combine wells with different configs")
        if not np.array_equal(self.wavelengths, other.wavelengths):
            raise ValueError("cannot combine wells with different wavelengths")
        if self.absorbance.shape != other.absorbance.shape:
            raise ValueError("cannot combine wells with different absorbance sizes")
        if not np.array_equal(self.time, other.time):
            raise ValueError("cannot combine wells with different time points")

        return WellData(
            time=self.time.copy(),
            absorbance=op(self.absorbance, other.absorbance),
            wavelengths=self.wavelengths.copy(),
            config=self.config,
        )

    def _apply_scalar(self, op) -> "WellData":
        if self.has_kinetics:
            new_rate = op(self.rate)
            result = WellData()
            result.rate = new_rate
            result.slope = new_rate
            return result

        return WellData(
            time=self.time.copy(),
            absorbance=op(self.absorbance),
            wavelengths=self.wavelengths.copy(),
            config=self.config,
        )

    def __add__(self, other):
        if isinstance(other, WellData):
            return self._combine(other, operator.add)
        if isinstance(other, numbers.Real):
            return self._apply_scalar(lambda x: x + other)
        return NotImplemented

    def __sub__(self, other):
        if isinstance(other, WellData):
            return self._combine(other, operator.sub)
        if isinstance(other, numbers.Real):
            return self._apply_scalar(lambda x: x - other)
        return NotImplemented

    def __mul__(self, other):
        if isinstance(other, numbers.Real):
            return self._apply_scalar(lambda x: x * other)
        return NotImplemented

    def __truediv__(self, other):
        if isinstance(other, numbers.Real):
            return self._apply_scalar(lambda x: x / other)
        return NotImplemented

    def __radd__(self, other):
        return self.__add__(other)

    def __rmul__(self, other):
        return self.__mul__(other)


class PlateData:

    def __init__(
        self,
        plate_name: str = "Unnamed Plate",
        config: Optional[AssayConfig] = None,
    ):
        self.plate_name = plate_name
        self.config = config

        # Data for each well
        self.wells: Dict[WellID, WellData] = {}

    def add_well_data(self, well_id: WellID, data: WellData) -> None:
        """Add or update data for a specific well.
        Propagates plate-level config to the well if the well has no config."""
        if data.config is None and self.config is not None:
            data.config = self.config
        self.wells[well_id] = data

    def get_well_data(self, well_id: WellID) -> Optional[WellData]:
        """Retrieve data for a specific well."""
        return self.wells.get(well_id)

    def get_rates(self) -> Dict[WellID, float]:
        return {
            well_id: data.rate
            for well_id, data in self.wells.items()
            if data.rate is not None
        }

    def get_concentrations(self, time: Optional[float] = None) -> Dict[WellID, float]:
        result = {}
        for well_id, data in self.wells.items():
            if data.concentration is None:
                continue
            if time is None:
                result[well_id] = float(data.concentration[-1])
            else:
                matches = np.where(np.isclose(data.time, time))[0]
                if len(matches) == 0:
                    raise ValueError(f"Time {time} not found in well {well_id}")
                result[well_id] = float(data.concentration[matches[0]])
        return result

    def get_wells_with_status(self, status: str) -> Dict[WellID, WellData]:
        return {
            well_id: data
            for well_id, data in self.wells.items()
            if data.status == status
        }

    def __repr__(self) -> str:
        n_wells = len(self.wells)
        n_with_kinetics = sum(1 for w in self.wells.values() if w.has_kinetics)
        return (f"PlateData(name={self.plate_name!r}, "
                f"wells={n_wells}, computed={n_with_kinetics})")

    # --- Arithmetic -------------------------------------------------------
    #
    # PlateData arithmetic delegates to the underlying WellData objects
    # item-wise. ``+`` / ``-`` work between two plates (which must have
    # exactly the same set of well IDs) or with a scalar; ``*`` / ``/`` work
    # only with a scalar. The result is a new PlateData carrying the left
    # operand's ``plate_name`` and ``config``; any error raised inside a
    # well propagates.

    def _binary(self, other, op) -> "PlateData":
        result = PlateData(plate_name=self.plate_name, config=self.config)

        if isinstance(other, PlateData):
            if set(self.wells) != set(other.wells):
                raise ValueError(
                    "cannot combine plates with different well IDs"
                )
            for well_id, well in self.wells.items():
                result.add_well_data(well_id, op(well, other.wells[well_id]))
            return result

        if isinstance(other, numbers.Real):
            for well_id, well in self.wells.items():
                result.add_well_data(well_id, op(well, other))
            return result

        return NotImplemented

    def __add__(self, other):
        return self._binary(other, operator.add)

    def __sub__(self, other):
        return self._binary(other, operator.sub)

    def __mul__(self, other):
        if isinstance(other, PlateData):
            return NotImplemented
        return self._binary(other, operator.mul)

    def __truediv__(self, other):
        if isinstance(other, PlateData):
            return NotImplemented
        return self._binary(other, operator.truediv)

    def __radd__(self, other):
        return self.__add__(other)

    def __rmul__(self, other):
        return self.__mul__(other)
