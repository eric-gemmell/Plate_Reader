
import numbers
import operator
from dataclasses import dataclass, field
from typing import Optional, Dict
import numpy as np
from numpy.typing import NDArray

from .plate import WellID

@dataclass
class AssayConfig:
    volume: float = 200.0 # in microliters
    blank_absorption: float = 0.042
    unit_absorption: float = 10.801 # in Absorption per mmol.L^-1
    absorption_cutoff: float = 2.5


@dataclass
class WellData:
    # Raw time-series data
    time: NDArray[np.float64] = field(default_factory=lambda: np.array([]))
    absorbance: NDArray[np.float64] = field(default_factory=lambda: np.array([]))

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
        """Ensure numpy arrays are the correct type."""
        if not isinstance(self.time, np.ndarray):
            self.time = np.array(self.time, dtype=np.float64)
        if not isinstance(self.absorbance, np.ndarray):
            self.absorbance = np.array(self.absorbance, dtype=np.float64)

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
        if self.absorbance.shape != other.absorbance.shape:
            raise ValueError("cannot combine wells with different absorbance sizes")
        if not np.array_equal(self.time, other.time):
            raise ValueError("cannot combine wells with different time points")

        return WellData(
            time=self.time.copy(),
            absorbance=op(self.absorbance, other.absorbance),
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

    @property
    def concentration_limit(self) -> Optional[float]:
        """Maximum measurable concentration before saturation."""
        if self.config is None:
            return None
        scale = 200.0 / self.config.volume
        return ((self.config.absorption_cutoff - self.config.blank_absorption)
                / self.config.unit_absorption) * scale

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
