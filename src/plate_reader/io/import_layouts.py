
import os
import csv
import string
from typing import Optional, List, Dict
import openpyxl

from ..models import PlateLayout, Well, WellID, WellType


def _str_to_well(raw: str) -> Well:
    raw = raw.strip()
    if not raw:
        return Well(WellType.EXPERIMENT, label="")

    _KNOWN_WELL_TYPES = {"control", "blank", "error", "experiment"}

    if ":" in raw:
        type_part, label_part = raw.split(":", 1)
        well_type_str = type_part.strip().lower()

        if well_type_str not in _KNOWN_WELL_TYPES:
            return Well(WellType.EXPERIMENT, label=raw)

        label = label_part.strip() or None
    else:
        well_type_str = raw.lower()
        label = None

    if well_type_str == "control":
        return Well(WellType.CONTROL, label=label)
    elif well_type_str == "blank":
        return Well(WellType.BLANK, label=label)
    elif well_type_str == "error":
        return Well(WellType.ERROR, label=label)
    elif well_type_str == "experiment":
        return Well(WellType.EXPERIMENT, label=label)
    else:
        return Well(WellType.EXPERIMENT, label=raw)


def _layout_from_grid(grid: List[List[str]], plate_name: str) -> PlateLayout:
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


def import_layout(filename: str, plate_name: Optional[str] = None) -> PlateLayout:
    extension = filename.rsplit(".", 1)[-1].lower()
    if extension == "xlsx":
        return import_excel_layout(filename, plate_name=plate_name)
    else:
        return import_tsv_layout(filename, plate_name=plate_name)
