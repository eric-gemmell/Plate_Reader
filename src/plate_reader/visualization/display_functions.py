import string
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from typing import Dict, List, Optional, Tuple

from ..models.plate import WellID

_DEFAULT_COLOURS = ["grey", "steelblue", "coral", "mediumseagreen", "mediumpurple", "darkorange"]


def _lighten(colour: str, amount: float = 0.5) -> Tuple[float, float, float]:
    rgb = np.array(to_rgb(colour))
    return tuple(rgb + (1 - rgb) * amount)


def plot_single_values(
    title: str,
    values: Dict[WellID, float],
    cmap: str = "viridis",
    figsize: Tuple[int, int] = (14, 6),
    filename: Optional[str] = None,
) -> None:
    if not isinstance(title, str):
        raise TypeError(f"title must be a str, got {type(title).__name__}")
    if not isinstance(values, dict):
        raise TypeError(f"values must be a dict, got {type(values).__name__}")
    if values and not all(isinstance(v, (int, float)) for v in values.values()):
        raise TypeError("all values in the dict must be numeric")

    rows, cols = 8, 12
    matrix = np.full((rows, cols), np.nan)

    for well_id, val in values.items():
        row = string.ascii_uppercase.index(well_id[0])
        col = int(well_id[1:]) - 1
        matrix[row, col] = val

    fig, ax = plt.subplots(figsize=figsize)
    im = ax.imshow(matrix, cmap=cmap, interpolation="nearest")

    cbar = plt.colorbar(im, ax=ax)
    cbar.set_label("Value", rotation=270, labelpad=20)

    ax.set_xticks(np.arange(cols))
    ax.set_yticks(np.arange(rows))
    ax.set_xticklabels(range(1, 13))
    ax.set_yticklabels(string.ascii_uppercase[:8])
    ax.set_title(title, fontsize=14, pad=15)

    for i in range(rows):
        for j in range(cols):
            if not np.isnan(matrix[i, j]):
                ax.text(j, i, f"{matrix[i, j]:.2f}",
                        ha="center", va="center", color="white", fontsize=7)

    plt.tight_layout()

    if filename:
        plt.savefig(filename, dpi=300, bbox_inches="tight")

    plt.show()


def plot_slopes(
    title: str,
    x_label: str,
    y_label: str,
    data: List[Dict],
    annotations: Optional[Dict[WellID, str]] = None,
    figsize: Tuple[int, int] = (20, 10),
    filename: Optional[str] = None,
) -> None:
    if not isinstance(title, str):
        raise TypeError(f"title must be str, got {type(title).__name__}")
    if not isinstance(x_label, str):
        raise TypeError(f"x_label must be str, got {type(x_label).__name__}")
    if not isinstance(y_label, str):
        raise TypeError(f"y_label must be str, got {type(y_label).__name__}")
    if not isinstance(data, list):
        raise TypeError(f"data must be a list, got {type(data).__name__}")
    if annotations is not None and not isinstance(annotations, dict):
        raise TypeError(f"annotations must be a dict, got {type(annotations).__name__}")

    if not data:
        return

    n_rows, n_cols = 8, 12
    fig, axs = plt.subplots(n_rows, n_cols, figsize=figsize)
    fig.subplots_adjust(hspace=0.5, wspace=0.5)

    default_colour_cycle = _DEFAULT_COLOURS

    for plate_idx, plate in enumerate(data):
        for well_id, well in plate.items():
            time = well["time"]      # KeyError if missing
            values = well["values"]  # KeyError if missing

            colour = well.get("colour", default_colour_cycle[plate_idx % len(default_colour_cycle)])
            if not isinstance(colour, str):
                raise TypeError(f"well colour must be str, got {type(colour).__name__}")
            trendline_colour = _lighten(colour)

            trendline_time = well.get("trendline_time")
            trendline_values = well.get("trendline_values")

            if trendline_time is not None and not isinstance(trendline_time, np.ndarray):
                raise TypeError(f"trendline_time must be np.ndarray, got {type(trendline_time).__name__}")
            if trendline_values is not None and not isinstance(trendline_values, np.ndarray):
                raise TypeError(f"trendline_values must be np.ndarray, got {type(trendline_values).__name__}")

            row = ord(well_id[0]) - ord('A')
            col = int(well_id[1:]) - 1
            ax = axs[row, col]

            ax.plot(time, values, color=colour, linewidth=1.5)

            if trendline_time is not None and trendline_values is not None:
                ax.plot(trendline_time, trendline_values, color=trendline_colour,
                        linestyle="--", linewidth=1, alpha=0.8)

            if annotations and well_id in annotations:
                ax.text(0.95, 0.95, annotations[well_id],
                        transform=ax.transAxes, fontsize=7,
                        verticalalignment='top', horizontalalignment='right',
                        bbox=dict(boxstyle="round", alpha=0.5, color='lightgrey'))

            if well_id[0] == "A":
                ax.set_title(well_id, fontsize=8)

    fig.supxlabel(x_label, fontsize=18)
    fig.supylabel(y_label, fontsize=18, x=0.01)
    fig.suptitle(title, fontsize=22)
    plt.tight_layout(rect=[0.015, 0.01, 1.0, 0.99])

    if filename:
        plt.savefig(filename, dpi=300, bbox_inches="tight")

    plt.show()
