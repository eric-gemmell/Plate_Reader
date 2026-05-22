"""
Parsers for plate reader data files.

This module provides parsers for different plate reader output formats:
- Tecan ASCII (.asc)
- CLARIOstar CSV (.csv)
- CLARIOstar Excel (.xlsx)
"""

import csv
import re
from typing import Dict, Tuple
import numpy as np
import chardet
from openpyxl import load_workbook
import string

from ..models import WellID, PlateData, WellData


def parse_time_to_seconds(time_str: str) -> float:
    """
    Convert time string to seconds.
    
    Handles formats like:
    - '2 (1 min 30 s)'
    - '32 (0 h 47 min)'
    - '15 (15 s)'
    
    Args:
        time_str: Time string to parse
        
    Returns:
        Time in seconds
    """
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
    """Create empty dictionary for all 96 wells."""
    return {
        f"{row}{col}": {"time": [], "abs": []}
        for row in string.ascii_uppercase[:8]
        for col in range(1, 13)
    }


def parse_tecan_ascii(filename: str, time_increment: float = 15) -> PlateData:
    """
    Parse Tecan ASCII format (.asc files).
    
    Format: Tab-separated rows with '<>' markers for time increments.
    
    Args:
        filename: Path to .asc file
        time_increment: Time between readings in seconds
        
    Returns:
        PlateData object with time-series absorbance data
    """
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
    plate_data = PlateData(plate_name=filename)
    
    for well_id, data in plate_dict.items():
        if data["time"]:  # Only add wells with data
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64)
            )
            plate_data.add_well_data(well_id, well_data)
    
    return plate_data


def parse_clariostar_csv(filename: str) -> PlateData:
    """
    Parse CLARIOstar CSV format.
    
    Format: CSV with 'Cycle N (time)' headers followed by plate data.
    
    Args:
        filename: Path to .csv file
        
    Returns:
        PlateData object with time-series absorbance data
    """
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
            elif row[0] in string.ascii_uppercase[:8] and current_time is not None:
                row_letter = row[0]
                for col_idx, absorbance in enumerate(row[1:13]):  # Columns 1-12
                    well_id = f"{row_letter}{col_idx + 1}"
                    try:
                        plate_dict[well_id]["time"].append(current_time)
                        plate_dict[well_id]["abs"].append(float(absorbance))
                    except (ValueError, IndexError):
                        continue

    # Convert to PlateData object
    plate_data = PlateData(plate_name=filename)
    
    for well_id, data in plate_dict.items():
        if data["time"]:
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64)
            )
            plate_data.add_well_data(well_id, well_data)
    
    return plate_data


def parse_clariostar_excel(filename: str) -> PlateData:
    """
    Parse CLARIOstar Excel format (.xlsx).
    
    Format: Excel file with 'Cycle N (time)' headers followed by plate data.
    
    Args:
        filename: Path to .xlsx file
        
    Returns:
        PlateData object with time-series absorbance data
    """
    plate_dict = _create_empty_plate_dict()
    workbook = load_workbook(filename=filename, data_only=True)
    sheet = workbook.active

    current_time = None

    for row in sheet.iter_rows(values_only=True):
        if not row or row[0] is None:
            continue
        
        # Check for cycle/time marker
        if isinstance(row[0], str) and "Cycle" in row[0]:
            time_str = row[0].replace("Cycle", "").strip()
            current_time = parse_time_to_seconds(time_str)
        
        # Check for data row
        elif row[0] in string.ascii_uppercase[:8] and current_time is not None:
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

    # Convert to PlateData object
    plate_data = PlateData(plate_name=filename)
    
    for well_id, data in plate_dict.items():
        if data["time"]:
            well_data = WellData(
                time=np.array(data["time"], dtype=np.float64),
                absorbance=np.array(data["abs"], dtype=np.float64)
            )
            plate_data.add_well_data(well_id, well_data)
    
    return plate_data


def load_plate_reader_data(filename: str, time_increment: float = 15) -> PlateData:
    """
    Auto-detect format and parse plate reader data.
    
    Supports:
    - Tecan ASCII (.asc)
    - CLARIOstar CSV (.csv)
    - CLARIOstar Excel (.xlsx)
    
    Args:
        filename: Path to data file
        time_increment: Time between readings for ASCII format (seconds)
        
    Returns:
        PlateData object with parsed data
        
    Raises:
        ValueError: If file format is not supported
    """
    extension = filename.split(".")[-1].lower()
    
    if extension == "asc":
        return parse_tecan_ascii(filename, time_increment)
    elif extension == "csv":
        return parse_clariostar_csv(filename)
    elif extension == "xlsx":
        return parse_clariostar_excel(filename)
    else:
        raise ValueError(f"Unsupported file format: .{extension}")


def load_kinetics_tsv(filename: str) -> PlateData:
    """
    Load kinetics data from TSV file.

    Expected format:
    - Header: Well  Rate  Status  [R_Squared]
    - Data rows: well_id, rate_value, status, [r_squared]

    Args:
        filename: Path to TSV file

    Returns:
        PlateData with loaded rate data
    """
    plate_data = PlateData(plate_name=filename)

    with open(filename, 'r', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')

        for row in reader:
            well_id = row['Well']

            well_data = WellData()
            well_data.rate = float(row['Rate'])
            well_data.slope = well_data.rate  # Alias
            well_data.status = row.get('Status', 'unknown')

            if 'R_Squared' in row and row['R_Squared']:
                well_data.r_squared = float(row['R_Squared'])

            plate_data.add_well_data(well_id, well_data)

    return plate_data
