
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
