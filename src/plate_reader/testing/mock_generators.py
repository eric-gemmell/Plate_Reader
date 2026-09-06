import string
import numpy as np

from ..models.kinetics import PlateData, WellData

MOCK_WAVELENGTH = 405.0


def generate_kinetic_plate(
    slope: float = 0.01,
    stdev: float = 0.001,
    intercept: float = 0.0,
    plate_name: str = "Mock Kinetic Plate",
    seed: int = 42,
) -> PlateData:
    rng = np.random.default_rng(seed)
    time = np.linspace(0, 60, 20)
    plate = PlateData(plate_name=plate_name)
    for row in string.ascii_uppercase[:8]:
        for col in range(1, 13):
            concentration = slope * time + intercept + rng.normal(0, stdev, len(time))
            well_data = WellData(
                time=time.copy(),
                absorbance=concentration.copy(),
                wavelengths=np.array([MOCK_WAVELENGTH]),
                concentration=concentration.copy(),
                slope=slope,
                intercept=intercept,
                rate=slope,
                r_squared=0.99,
                status="good",
            )
            plate.add_well_data(f"{row}{col}", well_data)
    return plate


def generate_unprocessed_plate(plate_name: str = "Mock Unprocessed Plate") -> PlateData:
    plate = PlateData(plate_name=plate_name)
    for row in string.ascii_uppercase[:8]:
        for col in range(1, 13):
            well_data = WellData(
                time=np.array([0.0]),
                absorbance=np.array([0.1]),
                wavelengths=np.array([MOCK_WAVELENGTH]),
            )
            plate.add_well_data(f"{row}{col}", well_data)
    return plate


def generate_single_value_plate(value: float = 1.0, plate_name: str = "Mock Plate") -> PlateData:
    plate = PlateData(plate_name=plate_name)
    for row in string.ascii_uppercase[:8]:
        for col in range(1, 13):
            well_data = WellData(
                time=np.array([0.0]),
                absorbance=np.array([value]),
                wavelengths=np.array([MOCK_WAVELENGTH]),
                concentration=np.array([value]),
            )
            plate.add_well_data(f"{row}{col}", well_data)
    return plate
