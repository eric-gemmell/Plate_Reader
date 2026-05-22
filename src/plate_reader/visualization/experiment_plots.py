import numpy as np
import matplotlib.pyplot as plt
from typing import Optional, List, Tuple
from collections import defaultdict

from ..models import Experiment, WellType, WellID


def plot_coefficient_of_variation(
    experiment: Experiment,
    well_type: WellType = WellType.CONTROL,
    title: Optional[str] = None,
    filename: Optional[str] = None,
    show_points: str = "auto",
    band: bool = False,
    show_median: bool = False,
    sort_desc: bool = False,
    figsize: Tuple[int, int] = (8, 5)
) -> float:
    rates_dict = experiment.get_rates_by_type(well_type)
    values = np.array(list(rates_dict.values()), dtype=float)

    if values.size == 0:
        print(f"No valid values found for well type '{well_type.value}'.")
        return np.nan

    sorted_values = np.sort(values)
    if sort_desc:
        sorted_values = sorted_values[::-1]

    mean_val = float(np.mean(sorted_values))
    std_val = float(np.std(sorted_values, ddof=1)) if sorted_values.size > 1 else 0.0
    cv = (std_val / mean_val) * 100 if mean_val != 0 else 0.0
    med_val = float(np.median(sorted_values))

    if title is None:
        title = f"Coefficient of Variation - {well_type.value}"

    if show_points == "auto":
        show_points = (sorted_values.size <= 20)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "axes.facecolor": "white",
        "figure.facecolor": "white",
        "axes.edgecolor": "0.2",
        "axes.linewidth": 0.8,
        "grid.color": "0.85",
        "grid.linewidth": 0.8,
        "grid.alpha": 1.0,
    })

    fig, ax = plt.subplots(figsize=figsize)

    x = np.arange(1, sorted_values.size + 1)

    ax.plot(x, sorted_values, linewidth=1.6, color="0.20", zorder=3)

    if show_points:
        ax.scatter(x, sorted_values, s=14, color="0.35", edgecolor="none", zorder=4)

    ax.axhline(mean_val, color="0.15", linestyle="--", linewidth=1.2,
              zorder=2, label=f"Mean = {mean_val:.2e}")
    if show_median:
        ax.axhline(med_val, color="0.35", linestyle=":", linewidth=1.2,
                  zorder=2, label=f"Median = {med_val:.2e}")

    if band and sorted_values.size > 1:
        ax.fill_between(
            [x.min(), x.max()],
            [mean_val - std_val, mean_val - std_val],
            [mean_val + std_val, mean_val + std_val],
            color="0.90",
            zorder=1,
            label=f"± SD = {std_val:.2e}"
        )

    ax.set_title(f"{title}\nCV = {cv:.2f}% (n={sorted_values.size})", pad=10)
    ax.set_xlabel("Wells (sorted by activity)")
    ax.set_ylabel("Rate (U)")

    ax.grid(True, axis="y")
    ax.grid(True, axis="x", linewidth=0.5, alpha=0.35)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    if sorted_values.size > 40:
        ax.set_xticks([])

    ax.legend(frameon=False, loc="best")

    fig.tight_layout()

    if filename:
        fig.savefig(filename, dpi=600, bbox_inches="tight")
        print(f"Plot saved to {filename}")

    plt.show()

    return cv


def plot_first_round_fold_improvement(
    experiments: List[Experiment],
    control_type: WellType = WellType.CONTROL,
    target_type: WellType = WellType.EXPERIMENT,
    title: Optional[str] = None,
    filename: Optional[str] = None,
    fold_threshold: float = 1.5,
    figsize: Tuple[int, int] = (18, 8)
) -> None:
    if not isinstance(experiments, list):
        experiments = [experiments]

    fold_data = []

    for exp in experiments:
        try:
            fold_dict = exp.compute_fold_improvement(control_type, target_type)
            for well_id, fold in fold_dict.items():
                label = f"{exp.name}_{well_id}"
                fold_data.append((fold, label))
        except Exception as e:
            print(f"[WARNING] Error processing experiment '{exp.name}': {e}")

    if not fold_data:
        print("No fold improvement data to plot.")
        return

    sorted_data = sorted(fold_data, key=lambda x: x[0], reverse=True)
    fold_values, labels = zip(*sorted_data)

    n_points = len(labels)
    indices = list(range(n_points))
    max_fold = max(fold_values)

    fig_width = max(figsize[0], n_points // 35)
    plt.figure(figsize=(fig_width, figsize[1]))

    plt.bar(indices, fold_values, color='skyblue', edgecolor='black', linewidth=0.5)
    plt.axhline(y=1, color='red', linestyle='--', linewidth=2, label='Baseline')

    top_5 = sorted_data[:5]
    top_5_text = "\n".join([f"{label}: {fold:.2f}" for fold, label in top_5])
    plt.text(
        n_points - min(150, n_points // 3),
        max_fold * 0.95,
        f"Top 5:\n{top_5_text}",
        fontsize=12,
        verticalalignment='top',
        bbox=dict(facecolor='white', alpha=0.8, edgecolor='black')
    )

    if title is None:
        title = "Fold Improvement Over Control"
    plt.title(title, fontsize=16, pad=15)
    plt.xlabel("Well Index", fontsize=14)
    plt.ylabel("Fold Improvement", fontsize=14)

    tick_interval = max(1, n_points // 30)
    xtick_positions = range(0, n_points, tick_interval)
    plt.xticks(ticks=xtick_positions, labels=[str(i) for i in xtick_positions])

    plt.tight_layout()

    if filename:
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Plot saved to {filename}")

    plt.show()

    print(f"\nVariants with fold improvement > {fold_threshold}:")
    print("-" * 60)
    for fold, label in sorted_data:
        if fold > fold_threshold:
            print(f"{label:<40} Fold: {fold:.2f}")
    print("-" * 60)


def plot_second_round_fold_improvement(
    experiments,
    filename: Optional[str] = None,
    fontsize: int = 12,
    figsize: Tuple[int, int] = (12, 6)
) -> None:
    if not isinstance(experiments, list):
        experiments = [experiments]

    grouped = defaultdict(list)

    for experiment in experiments:
        fold_dict = experiment.compute_fold_improvement()

        for well_id in fold_dict:
            well = experiment.plate_layout.layout.get(well_id)
            if well and well.well_type == WellType.EXPERIMENT and well.label:
                grouped[well.label].append(fold_dict[well_id])

    if not grouped:
        print("No valid experiment wells with fold improvement data found.")
        return

    sorted_groups = sorted(grouped.items(), key=lambda x: -np.mean(x[1]))
    exp_names = [name for name, _ in sorted_groups]
    means = [np.mean(values) for _, values in sorted_groups]
    stds = [np.std(values) for _, values in sorted_groups]

    palette = plt.get_cmap("tab20").colors
    bar_colors = [palette[i % len(palette)] for i in range(len(exp_names))]

    fig_width = max(figsize[0], len(exp_names) * 0.5)
    plt.figure(figsize=(fig_width, figsize[1]))
    plt.bar(range(len(exp_names)), means, yerr=stds, capsize=5, color=bar_colors, edgecolor='black')

    plt.axhline(1.0, color='red', linestyle='--', label='Baseline (Control = 1.0)')

    plt.xticks(
        ticks=range(len(exp_names)),
        labels=exp_names,
        rotation=90,
        fontsize=fontsize * 0.8
    )
    plt.yticks(fontsize=fontsize * 0.8)

    plt.ylabel("Fold Improvement", fontsize=fontsize)
    title = "SSM Second Round Fold Improvement" if len(experiments) > 1 else f"Fold Improvement: {experiments[0].name}"
    plt.title(title, fontsize=fontsize * 1.2)
    plt.xlabel("Experiment Variant", fontsize=fontsize)

    plt.tight_layout()

    if filename:
        plt.savefig(filename, dpi=300)
        print(f"Plot saved to {filename}")

    plt.show()
