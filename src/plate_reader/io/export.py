import csv
import string
from typing import Any, Dict, List, Optional

import numpy as np

from ..models import PlateData, Experiment


def save_kinetics_tsv(plate_data: PlateData, filename: str) -> None:
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f, delimiter='\t')
        
        # Header
        writer.writerow(['Well', 'Rate', 'Status', 'R_Squared'])
        
        # Data rows
        for well_id in sorted(plate_data.wells.keys()):
            well_data = plate_data.get_well_data(well_id)
            if well_data and well_data.rate is not None:
                r_sq = well_data.r_squared if well_data.r_squared is not None else ''
                writer.writerow([
                    well_id,
                    f"{well_data.rate:.6e}",
                    well_data.status,
                    f"{r_sq:.4f}" if r_sq != '' else ''
                ])
    
    print(f"Kinetics data saved to {filename}")


def save_final_concentrations_tsv(plate_data: PlateData, filename: str) -> None:
    with open(filename, 'w', newline='') as f:
        writer = csv.writer(f, delimiter='\t')
        
        # Header
        writer.writerow(['Well', 'Final_Concentration'])
        
        # Data rows
        for well_id in sorted(plate_data.wells.keys()):
            well_data = plate_data.get_well_data(well_id)
            if well_data and well_data.concentration is not None:
                if len(well_data.concentration) > 0:
                    final_conc = well_data.concentration[-1]
                    writer.writerow([well_id, f"{final_conc:.6e}"])
    
    print(f"Final concentrations saved to {filename}")


def _flatten_nested_dict(node: Any, prefix: List[str], out: List[tuple]) -> None:
    if isinstance(node, list):
        out.append((tuple(prefix), node))
    elif isinstance(node, dict):
        for key, child in node.items():
            _flatten_nested_dict(child, prefix + [key], out)


def save_structured_rates_tsv(experiment: Experiment, filename: str, separator: str = ":") -> None:
    nested = experiment.build_nested_rates_dict(separator=separator)

    # Flatten to list of (levels_tuple, rates_list)
    flat: List[tuple] = []
    _flatten_nested_dict(nested, [], flat)

    if not flat:
        print("No structured experiment rates to export.")
        return

    max_depth = max(len(levels) for levels, _ in flat)
    max_reps = max(len(rates) for _, rates in flat)

    # Header
    header: List[str] = [f"Level_{i+1}" for i in range(max_depth)]
    header += [f"Rep_{i+1}" for i in range(max_reps)]
    header += ["Mean", "Std", "N"]

    # Rows sorted by level tuple
    rows: List[List[str]] = []
    for levels, rates in sorted(flat, key=lambda x: x[0]):
        arr = np.array(rates)
        row: List[str] = list(levels) + [""] * (max_depth - len(levels))
        row += [f"{r:.6e}" for r in rates] + [""] * (max_reps - len(rates))
        mean = float(np.mean(arr))
        std = float(np.std(arr, ddof=1)) if len(rates) > 1 else 0.0
        row += [f"{mean:.6e}", f"{std:.6e}", str(len(rates))]
        rows.append(row)

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow(header)
        for row in rows:
            writer.writerow(row)

    print(f"Structured rates saved to {filename}")
