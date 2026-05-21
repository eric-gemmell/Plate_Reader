import string
import hashlib
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from typing import Optional, Dict, Tuple

from ..models import PlateLayout, PlateData, WellType, WellID


def _hash_color(name: str, palette: tuple) -> Tuple[float, float, float]:
    hash_val = int(hashlib.md5(name.encode()).hexdigest(), 16)
    return palette[hash_val % len(palette)]


def display_layout(plate_layout: PlateLayout, figsize: Tuple[int, int] = (12, 6)) -> None:
    rows = 8
    cols = 12
    color_matrix = np.zeros((rows, cols, 3))

    # Fixed colors for standard well types
    fixed_colors: Dict[str, str] = {
        "Error": "#B3B3B3",
        "Blank": "#39FF14",
        "Control": "#4169E1"
    }

    # Color palette for experiments
    experiment_palette = plt.get_cmap("tab20").colors

    # Assign colors
    for well_id, well in plate_layout.layout.items():
        row = string.ascii_uppercase.index(well_id[0])
        col = int(well_id[1:]) - 1

        if well.well_type == WellType.EXPERIMENT:
            color = _hash_color(well.label or "", experiment_palette)
        else:
            color = to_rgb(fixed_colors.get(well.well_type.value, "#FFFFFF"))

        color_matrix[row, col] = color

    # Create plot
    fig, ax = plt.subplots(figsize=figsize)
    ax.imshow(color_matrix, interpolation='nearest')

    # Set axis labels
    ax.set_xticks(np.arange(cols))
    ax.set_yticks(np.arange(rows))
    ax.set_xticklabels(range(1, 13))
    ax.set_yticklabels(string.ascii_uppercase[:8])
    ax.set_title(plate_layout.plate_name, fontsize=14, pad=15)

    # Add well type indicators (first letter)
    for well_id, well in plate_layout.layout.items():
        row = string.ascii_uppercase.index(well_id[0])
        col = int(well_id[1:]) - 1
        ax.text(col, row, well.well_type.value[0], 
               va='center', ha='center', fontsize=8, color='black')

    plt.tight_layout()
    plt.show()


def plot_final_concentrations(
    plate_data: PlateData,
    figsize: Tuple[int, int] = (14, 6),
    filename: Optional[str] = None
) -> None:
    rows = 8
    cols = 12
    
    # Initialize with NaN
    conc_matrix = np.full((rows, cols), np.nan)
    
    # Fill in final concentrations
    for well_id, well_data in plate_data.wells.items():
        if well_data.concentration is not None and len(well_data.concentration) > 0:
            row = string.ascii_uppercase.index(well_id[0])
            col = int(well_id[1:]) - 1
            conc_matrix[row, col] = well_data.concentration[-1]
    
    # Create plot
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(conc_matrix, cmap='viridis', interpolation='nearest')
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Final Concentration', rotation=270, labelpad=20)
    
    # Axis labels
    ax.set_xticks(np.arange(cols))
    ax.set_yticks(np.arange(rows))
    ax.set_xticklabels(range(1, 13))
    ax.set_yticklabels(string.ascii_uppercase[:8])
    ax.set_title(f'Final Concentrations: {plate_data.plate_name}', 
                fontsize=14, pad=15)
    
    # Add concentration values
    for i in range(rows):
        for j in range(cols):
            if not np.isnan(conc_matrix[i, j]):
                text = ax.text(j, i, f'{conc_matrix[i, j]:.2f}',
                             ha="center", va="center", color="white", fontsize=8)
    
    plt.tight_layout()
    
    if filename:
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Plot saved to {filename}")
    
    plt.show()


def display_rates(
    plate_data: PlateData,
    figsize: Tuple[int, int] = (14, 6),
    filename: Optional[str] = None
) -> None:
    rows = 8
    cols = 12
    
    # Initialize with NaN
    rate_matrix = np.full((rows, cols), np.nan)
    
    # Fill in rates
    for well_id, well_data in plate_data.wells.items():
        if well_data.rate is not None:
            row = string.ascii_uppercase.index(well_id[0])
            col = int(well_id[1:]) - 1
            rate_matrix[row, col] = well_data.rate
    
    # Create plot
    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(rate_matrix, cmap='plasma', interpolation='nearest')
    
    # Colorbar
    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label('Rate (U)', rotation=270, labelpad=20)
    
    # Axis labels
    ax.set_xticks(np.arange(cols))
    ax.set_yticks(np.arange(rows))
    ax.set_xticklabels(range(1, 13))
    ax.set_yticklabels(string.ascii_uppercase[:8])
    ax.set_title(f'Reaction Rates: {plate_data.plate_name}', 
                fontsize=14, pad=15)
    
    # Add rate values
    for i in range(rows):
        for j in range(cols):
            if not np.isnan(rate_matrix[i, j]):
                text = ax.text(j, i, f'{rate_matrix[i, j]:.2e}',
                             ha="center", va="center", color="white", fontsize=7)
    
    plt.tight_layout()
    
    if filename:
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Plot saved to {filename}")
    
    plt.show()


def create_default_layouts():
    from ..models import blank_well, control_well, experiment_well
    
    # All control plate
    all_control = PlateLayout(
        {f"{row}{col}": control_well()
         for row in string.ascii_uppercase[:8]
         for col in range(1, 13)},
        plate_name="All Control Plate"
    )
    
    # Standard control plate (controls with corner blanks)
    standard_control = all_control.adjust(
        {
            "A1": blank_well(), "A12": blank_well(),
            "H1": blank_well(), "H12": blank_well(),
            "D6": blank_well(), "E7": blank_well()
        },
        new_name="Standard Control Plate"
    )
    
    # All experiment plate
    all_experiment = PlateLayout(
        {f"{row}{col}": experiment_well(f"{row}{col}")
         for row in string.ascii_uppercase[:8]
         for col in range(1, 13)},
        plate_name="All Experiment Plate"
    )
    
    # Standard experiment plate (experiments with controls and blanks)
    standard_experiment = all_experiment.adjust(
        {
            "A1": blank_well(), "A12": blank_well(),
            "H1": blank_well(), "H12": blank_well(),
            "D6": blank_well(), "E7": blank_well(),
            "A2": control_well(), "A11": control_well(),
            "B12": control_well(), "E6": control_well(),
            "D7": control_well(), "G1": control_well(),
            "H2": control_well(), "H11": control_well()
        },
        new_name="Standard Experiment Plate"
    )
    
    return {
        "all_control": all_control,
        "standard_control": standard_control,
        "all_experiment": all_experiment,
        "standard_experiment": standard_experiment
    }
