"""
Parsers for plate layout files.

This module provides parsers for reading plate layouts from:
- TSV files
- Excel files
"""

import os
import csv
import string
from typing import Optional, List, Dict
import openpyxl

from ..models import PlateLayout, Well, WellID, WellType
from ..models import error_well, blank_well, control_well, experiment_well


def _str_to_well(raw: str) -> Well:
    """
    Parse a string into a Well object.
    
    Formats supported:
    - 'Control' -> control well with no label
    - 'Control:WT' -> control well with label 'WT'
    - 'Experiment:V123A' -> experiment well with label 'V123A'
    - 'V123A' (anything else) -> experiment well with that text as label
    
    Args:
        raw: String to parse
        
    Returns:
        Well object
    """
    raw = raw.strip()
    if not raw:
        return experiment_well("")

    _KNOWN_WELL_TYPES = {"control", "blank", "error", "experiment"}

    if ":" in raw:
        type_part, label_part = raw.split(":", 1)
        well_type_str = type_part.strip().lower()

        # Only treat as type:label when the first token is a known well type.
        # Otherwise the full string is a structured label (e.g. "ASTB_WT:0.1").
        if well_type_str not in _KNOWN_WELL_TYPES:
            return experiment_well(raw)

        label = label_part.strip() or None
    else:
        well_type_str = raw.lower()
        label = None

    if well_type_str == "control":
        return control_well(label)
    elif well_type_str == "blank":
        return blank_well(label)
    elif well_type_str == "error":
        return error_well(label)
    elif well_type_str == "experiment":
        return experiment_well(label)
    else:
        return experiment_well(raw)


def _layout_from_grid(grid: List[List[str]], plate_name: str) -> PlateLayout:
    """
    Create PlateLayout from 8x12 grid of strings.
    
    Args:
        grid: 8x12 grid where grid[row][col] is the well content
        plate_name: Name for the plate
        
    Returns:
        PlateLayout object
        
    Raises:
        ValueError: If grid is not exactly 8x12
    """
    if len(grid) != 8:
        raise ValueError(f"Grid must have 8 rows, got {len(grid)}")
    if any(len(row) != 12 for row in grid):
        raise ValueError("All rows must have 12 columns")

    layout_dict: Dict[WellID, Well] = {}

    for r, row_letter in enumerate(string.ascii_uppercase[:8]):  # A-H
        for c in range(12):  # 0-11
            well_id: WellID = f"{row_letter}{c + 1}"
            raw = grid[r][c].strip()

            # Empty string means use default (error well)
            if raw:
                layout_dict[well_id] = _str_to_well(raw)

    return PlateLayout(layout_dict, plate_name=plate_name)


def import_tsv_layout(filename: str, plate_name: Optional[str] = None) -> PlateLayout:
    """
    Import plate layout from TSV file.
    
    Expected format:
    - First row: header with column numbers
    - Subsequent 8 rows: Row letter (A-H) followed by 12 well definitions
    
    Example:
        \tCol1\tCol2\tCol3...
        A\tControl\tControl\tExperiment:V1...
        B\tBlank\tControl:WT\tExperiment:V2...
    
    Args:
        filename: Path to TSV file
        plate_name: Optional name for plate (defaults to filename)
        
    Returns:
        PlateLayout object
    """
    if plate_name is None:
        plate_name = os.path.splitext(os.path.basename(filename))[0]

    grid: List[List[str]] = []

    with open(filename, "r", newline="") as file:
        reader = csv.reader(file, delimiter="\t")
        next(reader)  # Skip header row

        for row in reader:
            if len(row) < 13:  # Need at least row label + 12 columns
                continue
            # Take columns 1-12 (skip row label at index 0)
            grid.append([cell.strip() for cell in row[1:13]])

    if len(grid) != 8:
        raise ValueError(f"TSV file must contain exactly 8 data rows, got {len(grid)}")

    return _layout_from_grid(grid, plate_name=plate_name)


def import_excel_layout(
    filename: str,
    plate_name: Optional[str] = None,
    sheet_name: Optional[str] = None
) -> PlateLayout:
    """
    Import plate layout from Excel file.
    
    The function searches for a plate block in the Excel sheet using anchors:
    - Cell containing 'A' with 'B' directly below
    - Cell containing '1' at position (anchor_row - 1, anchor_col + 1)
    
    This allows the plate layout to be positioned anywhere in the sheet.
    
    Args:
        filename: Path to Excel file
        plate_name: Optional name for plate (defaults to filename)
        sheet_name: Optional sheet name (defaults to active sheet)
        
    Returns:
        PlateLayout object
        
    Raises:
        ValueError: If plate block cannot be located
    """
    if plate_name is None:
        plate_name = os.path.splitext(os.path.basename(filename))[0]

    wb = openpyxl.load_workbook(filename=filename, data_only=True)
    ws = wb[sheet_name] if sheet_name is not None else wb.active

    # Read entire sheet into 2D array
    values: List[List[str]] = []
    for row in ws.iter_rows(values_only=True):
        values.append([("" if v is None else str(v).strip()) for v in row])

    # Find anchor cell 'A'
    anchor_r: Optional[int] = None
    anchor_c: Optional[int] = None

    for r, row in enumerate(values):
        for c, v in enumerate(row):
            if v == "A":
                # Verify 'B' is directly below
                if (r + 1 < len(values) and 
                    c < len(values[r + 1]) and 
                    values[r + 1][c] == "B"):
                    # Verify '1' is at (r-1, c+1)
                    if (r - 1 >= 0 and 
                        c + 1 < len(values[r - 1]) and 
                        values[r - 1][c + 1] == "1"):
                        anchor_r, anchor_c = r, c
                        break
        if anchor_r is not None:
            break

    if anchor_r is None or anchor_c is None:
        raise ValueError(
            "Could not locate plate block. Looking for 'A' with 'B' below "
            "and '1' at position (row-1, col+1)"
        )

    # Extract 8x12 grid starting from anchor
    grid: List[List[str]] = []
    for i in range(8):
        rr = anchor_r + i
        expected_row_label = string.ascii_uppercase[i]
        
        if rr >= len(values):
            raise ValueError(f"Sheet ends before row {expected_row_label}")
            
        actual_row_label = values[rr][anchor_c] if anchor_c < len(values[rr]) else ""
        if actual_row_label != expected_row_label:
            raise ValueError(
                f"Expected row label '{expected_row_label}' at "
                f"({rr}, {anchor_c}), got '{actual_row_label}'"
            )

        row_vals: List[str] = []
        for j in range(12):
            cc = anchor_c + 1 + j
            cell_val = values[rr][cc] if cc < len(values[rr]) else ""
            row_vals.append(cell_val)
        grid.append(row_vals)

    return _layout_from_grid(grid, plate_name=plate_name)


# Alias for backwards compatibility
import_layout = import_tsv_layout
