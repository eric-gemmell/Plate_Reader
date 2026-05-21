import string
from typing import Dict

from .plate import PlateLayout, WellID, Well, WellType


def all_control_plate(name: str = "All Control Plate") -> PlateLayout:
    layout: Dict[WellID, Well] = {
        f"{row}{col}": Well(WellType.CONTROL)
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }
    return PlateLayout(layout, plate_name=name)


def standard_control_plate(name: str = "Standard Control Plate") -> PlateLayout:
    base = all_control_plate(name)
    return base.adjust({
        "A1": WellType.BLANK, "A12": WellType.BLANK,
        "H1": WellType.BLANK, "H12": WellType.BLANK,
        "D6": WellType.BLANK, "E7": WellType.BLANK
    }, new_name=name)


def all_experiment_plate(name: str = "All Experiment Plate") -> PlateLayout:
    layout: Dict[WellID, Well] = {
        f"{row}{col}": Well(WellType.EXPERIMENT, label=f"{row}{col}")
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }
    return PlateLayout(layout, plate_name=name)


def standard_experiment_plate(name: str = "Standard Experiment Plate") -> PlateLayout:
    base = all_experiment_plate(name)
    return base.adjust({
        "A1": WellType.BLANK, "A12": WellType.BLANK,
        "H1": WellType.BLANK, "H12": WellType.BLANK,
        "D6": WellType.BLANK, "E7": WellType.BLANK,
        "A2": WellType.CONTROL, "A11": WellType.CONTROL,
        "B12": WellType.CONTROL, "E6": WellType.CONTROL,
        "D7": WellType.CONTROL, "G1": WellType.CONTROL,
        "H2": WellType.CONTROL, "H11": WellType.CONTROL
    }, new_name=name)


# Pre-instantiated layouts for quick access
ALL_CONTROL_PLATE = all_control_plate()
STANDARD_CONTROL_PLATE = standard_control_plate()
ALL_EXPERIMENT_PLATE = all_experiment_plate()
STANDARD_EXPERIMENT_PLATE = standard_experiment_plate()