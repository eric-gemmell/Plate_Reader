import csv
import re
import os
from typing import Dict, Tuple
import numpy as np
import chardet
from openpyxl import load_workbook
import string

from ..models import WellID, PlateData, WellData

# Wavelength assumed for the single-channel formats, which record only one
# absorbance per well and never say which channel it came from.
DEFAULT_WAVELENGTH = 405.0


def parse_time_to_seconds(time_str: str) -> float:
    hours_match = re.search(r"(\d+)\s*h", time_str)
    minutes_match = re.search(r"(\d+)\s*min", time_str)
    seconds_match = re.search(r"(\d+)\s*s", time_str)

    total_seconds = 0.0

    if hours_match:
        total_seconds += int(hours_match.group(1)) * 3600
    if minutes_match:
        total_seconds += int(minutes_match.group(1)) * 60
    if seconds_match:
        total_seconds += int(seconds_match.group(1))

    return total_seconds


def _create_empty_plate_dict() -> Dict[WellID, Dict[str, list]]:
    return {
        f"{row}{col}": {"time": [], "abs": []}
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }


def parse_tecan_ascii(
    filename: str,
    time_increment: float = 15,
    wavelength: float = DEFAULT_WAVELENGTH,
) -> PlateData:
    # Detect encoding
    with open(filename, "rb") as f:
        rawdata = f.read()
        encoding = chardet.detect(rawdata)["encoding"]

    plate_dict = _create_empty_plate_dict()
    current_time = 0.0

    with open(filename, "r", encoding=encoding) as f:
        for line in f:
            if line.startswith("<>"):
                current_time += time_increment
            else:
                parts = line.strip().split("\t")
                if len(parts) < 2:
                    continue

                row_letter = parts[0]
                if row_letter not in string.ascii_uppercase[:8]:
                    continue

                for col_idx, abs_value in enumerate(parts[1:]):
                    if col_idx >= 12:  # Only 12 columns
                        break

                    well_id = f"{row_letter}{col_idx + 1}"
                    try:
                        # Handle overflow and European decimal separator
                        value = float(
                            abs_value.replace(",", ".").replace("Overflow", "4")
                        )
                        plate_dict[well_id]["time"].append(current_time)
                        plate_dict[well_id]["abs"].append(value)
                    except ValueError:
                        continue

    # Convert to PlateData object
    plate_name = os.path.splitext(os.path.basename(filename))[0]
    plate_data = PlateData(plate_name=plate_name)
    
    for well_id, data in plate_dict.items():
        if data["time"]:  # Only add wells with data
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64),
                wavelengths=np.array([wavelength], dtype=np.float64),
            )
            plate_data.add_well_data(well_id, well_data)
    
    return plate_data


def parse_clariostar_csv(
    filename: str,
    wavelength: float = DEFAULT_WAVELENGTH,
) -> PlateData:
    plate_dict = _create_empty_plate_dict()
    current_time = None

    with open(filename, "r") as csvfile:
        reader = csv.reader(csvfile)
        for row in reader:
            if not row:
                continue

            # Check for cycle/time marker
            if "Cycle" in row[0]:
                time_str = row[0].replace("Cycle", "").strip()
                current_time = parse_time_to_seconds(time_str)

            # Check for data row
            elif len(row[0]) == 1 and row[0] in string.ascii_uppercase[:8] and current_time is not None:
                row_letter = row[0]
                for col_idx, absorbance in enumerate(row[1:13]):  # Columns 1-12
                    well_id = f"{row_letter}{col_idx + 1}"
                    try:
                        plate_dict[well_id]["time"].append(current_time)
                        plate_dict[well_id]["abs"].append(float(absorbance))
                    except (ValueError, IndexError):
                        continue

    # Convert to PlateData object
    plate_name = os.path.splitext(os.path.basename(filename))[0]
    plate_data = PlateData(plate_name=plate_name)
    
    for well_id, data in plate_dict.items():
        if data["time"]:
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64),
                wavelengths=np.array([wavelength], dtype=np.float64),
            )
            plate_data.add_well_data(well_id, well_data)
    
    return plate_data


def parse_clariostar_excel(
    filename: str,
    wavelength: float = DEFAULT_WAVELENGTH,
) -> PlateData:
    plate_dict = _create_empty_plate_dict()
    workbook = load_workbook(filename=filename, data_only=True)
    sheet = workbook.active

    current_time = None
    endpoint_rows = []  # collect data rows in case there are no Cycle markers

    for row in sheet.iter_rows(values_only=True):
        if not row or row[0] is None:
            continue

        # Check for cycle/time marker
        if isinstance(row[0], str) and "Cycle" in row[0]:
            time_str = row[0].replace("Cycle", "").strip()
            current_time = parse_time_to_seconds(time_str)

        # Check for data row
        elif row[0] in string.ascii_uppercase[:8]:
            if current_time is not None:
                _parse_excel_data_row(row, current_time, plate_dict)
            else:
                endpoint_rows.append(row)

    # Endpoint file: no Cycle markers found, treat all data rows as t=0
    if current_time is None:
        for row in endpoint_rows:
            _parse_excel_data_row(row, 0.0, plate_dict)

    # Convert to PlateData object
    plate_name = os.path.splitext(os.path.basename(filename))[0]
    plate_data = PlateData(plate_name=plate_name)

    for well_id, data in plate_dict.items():
        if data["time"]:
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64),
                wavelengths=np.array([wavelength], dtype=np.float64),
            )
            plate_data.add_well_data(well_id, well_data)

    return plate_data


def _parse_excel_data_row(row: tuple, current_time: float, plate_dict: dict) -> None:
    row_letter = row[0]
    for col_idx in range(12):
        if col_idx + 1 >= len(row):
            break
        well_id = f"{row_letter}{col_idx + 1}"
        absorbance = row[col_idx + 1]
        if absorbance is not None:
            try:
                plate_dict[well_id]["time"].append(current_time)
                plate_dict[well_id]["abs"].append(float(absorbance))
            except (ValueError, TypeError):
                continue


def load_plate_reader_data(filename: str, time_increment: float = 15) -> PlateData:
    extension = filename.split(".")[-1].lower()

    if extension in ("asc", "txt"):
        return parse_tecan_ascii(filename, time_increment)
    elif extension == "csv":
        return parse_clariostar_csv(filename)
    elif extension == "xlsx":
        if is_spectrum_workbook(filename):
            return parse_clariostar_spectrum_excel(filename)
        return parse_clariostar_excel(filename)
    else:
        raise ValueError(f"Unsupported file format: .{extension}")


# def load_kinetics_tsv(filename: str) -> PlateData:
#     plate_name = os.path.splitext(os.path.basename(filename))[0]
#     plate_data = PlateData(plate_name=plate_name)

#     with open(filename, 'r', newline='') as f:
#         reader = csv.DictReader(f, delimiter='\t')

#         for row in reader:
#             well_id = row['Well']

#             well_data = WellData()
#             well_data.rate = float(row['Rate'])
#             well_data.slope = well_data.rate  # Alias
#             well_data.status = row.get('Status', 'unknown')

#             if 'R_Squared' in row and row['R_Squared']:
#                 well_data.r_squared = float(row['R_Squared'])

#             plate_data.add_well_data(well_id, well_data)

#     return plate_data


# --- Spectral ClarioStar exports ---------------------------------------
#
# These files are laid out one well per row and one column per
# (timepoint, wavelength) pair, so a 145-timepoint scan over 66 wavelengths
# is 9570 data columns. Three header rows describe them:
#
#     Well | Content        | Raw Data (Abs Spectrum) | ...
#          | Time           | 0 h                     | 0 h 30 min | ...
#          | Wavelength [nm]| 405                     | 405        | ...
#
# The columns arrive in wavelength-major blocks, but nothing below relies on
# that: each column is placed using its own two header values.

_WELL_ID_PATTERN = re.compile(r"^([A-H])(\d{1,2})$")
_N_HEADER_COLUMNS = 2  # 'Well' and 'Content'


def normalise_well_id(raw: str) -> str:
    """``'A01'`` -> ``'A1'``. Spectral exports zero-pad, the rest of us don't."""
    match = _WELL_ID_PATTERN.match(str(raw).strip())
    if not match:
        raise ValueError(f"not a well ID: {raw!r}")
    row_letter, column = match.groups()
    return f"{row_letter}{int(column)}"


def is_spectrum_workbook(filename: str) -> bool:
    """True if this .xlsx is a spectrum export rather than a single-channel one."""
    workbook = load_workbook(filename=filename, data_only=True, read_only=True)
    try:
        sheet = workbook.active
        for row in sheet.iter_rows(min_row=1, max_row=40, max_col=2, values_only=True):
            if len(row) > 1 and isinstance(row[1], str) and "Wavelength" in row[1]:
                return True
        return False
    finally:
        workbook.close()


def parse_clariostar_spectrum_excel(filename: str) -> PlateData:
    """Read a ClarioStar absorbance-spectrum export into a PlateData.

    Each well ends up with ``absorbance`` shaped (n_times, n_wavelengths).
    """
    workbook = load_workbook(filename=filename, data_only=True, read_only=True)
    try:
        rows = workbook.active.iter_rows(values_only=True)

        time_labels = None
        wavelengths = None
        well_rows = []

        for row in rows:
            if not row:
                continue
            label = row[1] if len(row) > 1 else None
            if isinstance(label, str):
                if label.strip() == "Time":
                    time_labels = row[_N_HEADER_COLUMNS:]
                    continue
                if "Wavelength" in label:
                    wavelengths = row[_N_HEADER_COLUMNS:]
                    continue
            if isinstance(row[0], str) and _WELL_ID_PATTERN.match(row[0].strip()):
                well_rows.append(row)
    finally:
        workbook.close()

    if time_labels is None or wavelengths is None:
        raise ValueError(
            f"{filename} does not look like a spectrum export: "
            "no 'Time' and 'Wavelength [nm]' header rows found"
        )

    columns = [
        (t, w)
        for t, w in zip(time_labels, wavelengths)
        if t is not None and w is not None
    ]
    if not columns:
        raise ValueError(f"{filename} has no (time, wavelength) data columns")

    # Time keeps its order of appearance; wavelengths are sorted ascending.
    unique_times = list(dict.fromkeys(t for t, _ in columns))
    unique_wavelengths = sorted({float(w) for _, w in columns})

    time_position = {t: i for i, t in enumerate(unique_times)}
    wavelength_position = {w: i for i, w in enumerate(unique_wavelengths)}

    # Precomputed scatter targets, so each well is one vectorised assignment
    # and the wavelength-major blocking never has to be assumed.
    time_index = np.array([time_position[t] for t, _ in columns])
    wavelength_index = np.array([wavelength_position[float(w)] for _, w in columns])

    time = np.array([parse_time_to_seconds(str(t)) for t in unique_times], dtype=np.float64)
    wavelength_axis = np.array(unique_wavelengths, dtype=np.float64)

    plate_data = PlateData(plate_name=os.path.splitext(os.path.basename(filename))[0])

    for row in well_rows:
        values = np.array(
            [
                np.nan if v is None else float(v)
                for v, (t, w) in zip(row[_N_HEADER_COLUMNS:], zip(time_labels, wavelengths))
                if t is not None and w is not None
            ],
            dtype=np.float64,
        )

        absorbance = np.full((len(unique_times), len(unique_wavelengths)), np.nan)
        absorbance[time_index, wavelength_index] = values

        plate_data.add_well_data(
            normalise_well_id(row[0]),
            WellData(time=time.copy(), absorbance=absorbance, wavelengths=wavelength_axis.copy()),
        )

    return plate_data
