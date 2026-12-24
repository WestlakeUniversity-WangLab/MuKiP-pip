import os
import csv
import numpy as np

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt

def parse_axis_labels(label_str):
    """Extract A (Y-axis label) and B (X-axis label) from a string like 'A\\B'"""
    label_str = label_str.strip()
    if '\\' in label_str:
        a, b = label_str.split('\\', 1)
        return a.strip(), b.strip()
    else:
        return "Y", "X"

def read_csv_matrix(file_path):
    """Read CSV file into a 2D list of strings"""
    with open(file_path, newline='', encoding='utf-8') as f:
        reader = csv.reader(f)
        matrix = [row for row in reader]
    return matrix

def to_float_or_nan(s):
    """Convert string to float; return np.nan if conversion fails"""
    try:
        return float(s)
    except ValueError:
        return np.nan

def plot_2d(csv_path, fig_size=None, dpi=None, contour_kw=None, clabel_kw=None, contourf_kw=None, data_type=None,
            annotation=None):
    # Read raw data
    data = read_csv_matrix(csv_path)
    title = os.path.splitext(os.path.basename(csv_path))[0]

    if not data or len(data) < 2 or len(data[0]) < 2:
        raise ValueError("Invalid CSV format: at least a 2x2 grid (including header) is required.")

    # Parse top-left cell (e.g., "A\\B")
    top_left = data[0][0]
    ylabel, xlabel = parse_axis_labels(top_left)

    # Extract X values (first row, skip first element)
    x_vals_str = data[0][1:]
    x_vals = np.array([to_float_or_nan(x) for x in x_vals_str])
    x_vals = x_vals[~np.isnan(x_vals)]

    # Extract Y values (first column, skip first element)
    y_vals_str = [row[0] for row in data[1:]]
    y_vals = np.array([to_float_or_nan(y) for y in y_vals_str])
    y_vals = y_vals[~np.isnan(y_vals)]

    # Extract Z data
    z_rows = []
    for i in range(1, len(data)):
        row = data[i]
        z_row = []
        for j in range(1, min(len(row), len(x_vals_str) + 1)):
            z_row.append(to_float_or_nan(row[j]))
        while len(z_row) < len(x_vals):
            z_row.append(np.nan)
        z_rows.append(z_row[:len(x_vals)])

    Z = np.array(z_rows, dtype=float)

    # Validate dimensions
    if Z.shape[0] != len(y_vals) or Z.shape[1] != len(x_vals):
        print(f"Warning: Data shape {Z.shape} doesn't match Y({len(y_vals)}) × X({len(x_vals)}).")

    # Create meshgrid
    X, Y = np.meshgrid(x_vals, y_vals)

    if data_type == 'TOF':
        Z = np.log10(Z, where=Z > 0, out=np.full_like(Z, np.nan))
        title = f"log({title})"

    Z = np.ma.masked_invalid(Z)
    if not Z.count():
        return  # No plottable values, e.g. a DRC writer before map_drc.
    z_min, z_max = Z.min(), Z.max()

    # Plot
    if not fig_size:
        fig_size = (9, 6)
    if dpi is None:
        dpi = 100
    plt.figure(figsize=fig_size, dpi=dpi)

    levels = 41
    if data_type == "Degree of rate control":
        vmax_abs = min(max(abs(z_min), abs(z_max)), 5.0) or 1.0
        levels = np.linspace(-vmax_abs, vmax_abs, levels)

    if z_min < z_max:
        if not contour_kw:
            contour_kw = {'levels': levels, 'colors': 'black', 'linewidths': 0.5}
        contour = plt.contour(X, Y, Z, **contour_kw)

        if not clabel_kw:
            clabel_kw = {'inline': True, 'fontsize': 8}
        plt.clabel(contour, **clabel_kw)

    if not contourf_kw:
        if data_type == "Degree of rate control":
            contourf_kw = {'levels': levels, 'cmap': 'coolwarm', 'extend': 'both'}
        elif data_type == "selectivity":
            contourf_kw = {'levels': levels, 'cmap': 'autumn_r'}
        else:
            contourf_kw = {'levels': levels, 'cmap': 'jet'}
    filled = plt.contourf(X, Y, Z, **contourf_kw)
    plt.colorbar(filled)

    if annotation:
        for text, pos in annotation.items():
            x, y = pos
            plt.plot(x, y, 'o', color='k', markersize=4)
            plt.annotate(text, xy=(x, y), fontsize=16)
        plt.xlim(min(x_vals), max(x_vals))
        plt.ylim(min(y_vals), max(y_vals))

    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.tight_layout()
    plt.savefig(os.path.splitext(csv_path)[0] + '.png')
    plt.close()
