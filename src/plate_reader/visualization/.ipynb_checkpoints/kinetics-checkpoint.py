import numpy as np
import matplotlib.pyplot as plt
from typing import Optional, List, Dict, Tuple
import string

from ..models import PlateData, WellID


def plot_well_kinetics(
    plate_data: PlateData,
    well_ids: Optional[List[WellID]] = None,
    figsize: Tuple[int, int] = (20, 10),
    filename: Optional[str] = None
) -> None:
    n_rows = 8
    n_cols = 12

    fig, axs = plt.subplots(n_rows, n_cols, figsize=figsize)
    fig.subplots_adjust(hspace=0.5, wspace=0.5)

    # Plot all wells if none specified
    if well_ids is None:
        well_ids = list(plate_data.wells.keys())

    for well_id in well_ids:
        # Determine position in grid
        row = ord(well_id[0]) - ord('A')
        col = int(well_id[1:]) - 1

        well_data = plate_data.get_well_data(well_id)

        if well_data is None or well_data.concentration is None:
            axs[row, col].axis('off')
            continue

        # Color based on status
        plot_color = 'steelblue' if well_data.status == "good" else 'darkred'
        axs[row, col].plot(well_data.time, well_data.concentration, color=plot_color)

        # Plot trendline for good wells
        if well_data.status == "good" and well_data.slope is not None:
            intercept = well_data.intercept
            slope = well_data.slope
            trendline = slope * well_data.time + intercept

            # Limit trendline to before saturation (concentration limit)
            trendline_limit = (well_data.stop_index if well_data.stop_index is not None
                             else len(well_data.concentration))

            axs[row, col].plot(well_data.time[:trendline_limit],
                             trendline[:trendline_limit],
                             color='black', linestyle='--', alpha=0.5)

            # Add rate annotation
            axs[row, col].text(0.05, 0.95, f"Rate: {well_data.rate:.2E} U",
                             transform=axs[row, col].transAxes, fontsize=7,
                             verticalalignment='top',
                             bbox=dict(boxstyle="round", alpha=0.5, color='lightgrey'))

        # Add title only for top row
        if well_id[0] == "A":
            axs[row, col].set_title(well_id)

    if filename:
        plt.savefig(filename, dpi=300)
        print(f"Plot saved to {filename}")

    plt.show()


def plot_reaction_vs_hydrolysis(
    hydrolysis_plate: PlateData,
    reaction_plate: PlateData,
    filename: Optional[str] = None,
    figsize: Tuple[int, int] = (20, 10)
) -> None:
    n_rows, n_cols = 8, 12
    
    # Find global max concentration for consistent y-axis
    max_conc = 0.0
    
    for well_id in reaction_plate.wells.keys():
        rxn_data = reaction_plate.get_well_data(well_id)
        hydro_data = hydrolysis_plate.get_well_data(well_id)
        
        for data in [rxn_data, hydro_data]:
            if data and data.concentration is not None:
                max_val = np.nanmax(data.concentration)
                if max_val > max_conc:
                    max_conc = max_val
    
    # Pad y-axis slightly
    y_max = max_conc * 1.05 if max_conc > 0 else 0.25
    
    # Create subplot grid
    fig, axs = plt.subplots(n_rows, n_cols, figsize=figsize)
    fig.subplots_adjust(hspace=0.5, wspace=0.5)
    
    # Plot each well
    for well_id in reaction_plate.wells.keys():
        row = string.ascii_uppercase.index(well_id[0])
        col = int(well_id[1:]) - 1
        ax = axs[row, col]
        
        rxn_data = reaction_plate.get_well_data(well_id)
        hydro_data = hydrolysis_plate.get_well_data(well_id)
        
        rxn_good = rxn_data and rxn_data.status == "good"
        hydro_good = hydro_data and hydro_data.status == "good"
        
        # Gray out background if either is bad
        if not rxn_good or not hydro_good:
            ax.set_facecolor('lightgrey')
        
        # Plot hydrolysis curve
        if hydro_data and hydro_data.concentration is not None:
            color = 'darkred' if not hydro_good else 'grey'
            ax.plot(hydro_data.time, hydro_data.concentration, 
                   color=color, label="Hydrolysis", linewidth=1.5)
            
            # Plot fitted line if available
            if (hydro_good and hydro_data.slope is not None and 
                hydro_data.intercept is not None):
                stop_idx = hydro_data.stop_index or len(hydro_data.time)
                time_fit = hydro_data.time[:stop_idx]
                conc_fit = hydro_data.slope * time_fit + hydro_data.intercept
                ax.plot(time_fit, conc_fit, linestyle="--", 
                       color='black', alpha=0.5, linewidth=1)
        
        # Plot reaction curve
        if rxn_data and rxn_data.concentration is not None:
            color = 'darkred' if not rxn_good else 'steelblue'
            ax.plot(rxn_data.time, rxn_data.concentration, 
                   color=color, label="Reaction", linewidth=1.5)
            
            # Plot fitted line if available
            if (rxn_good and rxn_data.slope is not None and 
                rxn_data.intercept is not None):
                stop_idx = rxn_data.stop_index or len(rxn_data.time)
                time_fit = rxn_data.time[:stop_idx]
                conc_fit = rxn_data.slope * time_fit + rxn_data.intercept
                ax.plot(time_fit, conc_fit, linestyle="--", 
                       color='black', alpha=0.5, linewidth=1)
            
            # Add rate annotation
            if rxn_good and rxn_data.slope is not None:
                ax.text(0.05, 0.95, f"Rate: {rxn_data.rate:.2e} U",
                       transform=ax.transAxes, fontsize=7, 
                       verticalalignment='top',
                       bbox=dict(boxstyle="round", alpha=0.5, 
                                color='lightgrey'))
        
        ax.set_ylim(0, y_max)
        ax.set_xticks([])
        ax.set_yticks([])
        
        # Label top row with well IDs
        if well_id.startswith("A"):
            ax.set_title(well_id, fontsize=8)
    
    plt.suptitle("Reaction vs. Hydrolysis Comparison", fontsize=16, y=0.995)
    
    if filename:
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Overlay plot saved to {filename}")
    
    plt.show()

