from __future__ import annotations
import string
import copy
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict

# Type alias for well identifiers (e.g., "A1", "H12")
WellID = str


class WellType(str, Enum):
    ERROR = "Error"
    BLANK = "Blank"
    CONTROL = "Control"
    EXPERIMENT = "Experiment"


@dataclass
class Well:

    well_type: WellType
    label: Optional[str] = None

    def __str__(self) -> str:
        if self.label:
            return f"{self.well_type.value}:{self.label}"
        return self.well_type.value

    def __repr__(self) -> str:
        return f"Well(well_type={self.well_type}, label={self.label!r})"

    def is_type(self, well_type: str) -> bool:
        if isinstance(well_type, WellType):
            return self.well_type == well_type
        return self.well_type.value.lower() == well_type.lower()


class PlateLayout:

    def __init__(
        self,
        layout_dict: Optional[Dict[WellID, Well]] = None,
        plate_name: str = "Unnamed Plate"
    ) -> None:
        self.plate_name = plate_name
        
        # Initialize all 96 wells as errors by default
        self.layout: Dict[WellID, Well] = {
            f"{row}{col}": Well(WellType.ERROR)
            for row in string.ascii_uppercase[:8]
            for col in range(1, 13)
        }

        # Override with provided layout
        if layout_dict:
            for well_id, well in layout_dict.items():
                if well_id in self.layout:
                    self.layout[well_id] = well
                else:
                    raise ValueError(f"Invalid well ID: {well_id}")

    def adjust(self, changes: Dict[WellID, Well | WellType], new_name: Optional[str] = None) -> PlateLayout:
        new_layout = copy.deepcopy(self.layout)
        for well_id, value in changes.items():
            if well_id not in new_layout:
                raise ValueError(f"Invalid well ID: {well_id}")

            if isinstance(value, WellType):
                new_layout[well_id] = Well(value)
            elif isinstance(value, Well):
                new_layout[well_id] = value
            else:
                raise ValueError(f"Invalid value for well {well_id}: must be WellType or Well")

        return PlateLayout(new_layout, plate_name=new_name if new_name else self.plate_name)

    def get_wells_by_type(self, well_type: WellType) -> Dict[WellID, Well]:
        return {
            well_id: well
            for well_id, well in self.layout.items()
            if well.well_type == well_type
        }

    def get_wells_by_label(self, label: str) -> Dict[WellID, Well]:
        return {
            well_id: well
            for well_id, well in self.layout.items()
            if well.label == label
        }

    def __repr__(self) -> str:
        type_counts = {}
        for well in self.layout.values():
            type_counts[well.well_type] = type_counts.get(well.well_type, 0) + 1
        
        return (f"PlateLayout(name={self.plate_name!r}, "
                f"wells={type_counts})")
