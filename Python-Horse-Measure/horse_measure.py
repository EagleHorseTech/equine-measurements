"""
horse_measure.py  v5
=================
Interactive horse back measurement, 3-D coordinate entry and chart preview tool.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 LEARNING PROJECT — STEP-BY-STEP GUIDE FOR HIGH SCHOOL STUDENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
This program is a great way to see how Python is used in a real-world
science application.  Here is a road map of the key ideas you will
encounter as you read through the code:

  SECTION 1  — Imports & dependency checking
               Learn: what libraries are, how to handle missing ones
  SECTION 2  — Colour palette & constants
               Learn: named constants, hex colour codes, list comprehensions
  SECTION 3  — Data model & helper functions
               Learn: maths functions, 2-D lists, lambda expressions
  SECTION 4  — Static chart generators (Matplotlib + NumPy)
               Learn: 3-D plotting, meshgrids, saving figures to files
  SECTION 5  — Interactive 3-D chart
               Learn: switching graphics backends at runtime, non-blocking windows
  SECTION 6  — PDF builder (ReportLab)
               Learn: programmatic PDF creation, tables, flowable layouts
  SECTION 7  — ScrollableFrame helper class
               Learn: composition pattern, tkinter canvas tricks
  SECTION 8  — HorseMeasureApp main class (tkinter GUI)
               Learn: object-oriented GUIs, event-driven programming,
                      threading, file dialogs, CSV and JSON I/O

HOW TO RUN:
    python horse_measure.py

INSTALL DEPENDENCIES (one time):
    pip install matplotlib numpy reportlab Pillow

FILES NEEDED (in the assets/ subfolder alongside this script):
    assets/horse_axes.png   — coordinate system reference image

NEW IN v5:
    - Comprehensive step-by-step educational comments added throughout
    - Instructions tab updated to highlight the Measurement Guide tab
    - All previous v4 features retained:
        • Default Z values = formula + 5.0
        • Interactive rotatable 3-D Chart A in a live matplotlib window
        • Reduce Data / Restore Data for origin-normalisation
        • Save CSV / Load CSV for X,Y,Z data
        • Save Session / Load Session (JSON)
"""

# =============================================================================
# SECTION 1 — IMPORTS & DEPENDENCY CHECKING
# =============================================================================
# Python comes with many "standard library" modules built in, but some
# powerful tools (like plotting and PDF creation) need to be installed
# separately.  We import everything we need here, at the top of the file,
# so that anyone reading the code can immediately see what it depends on.
#
# Standard library modules (already included with Python — no install needed):
#   os         — file paths, checking if files exist
#   sys        — exiting the program, inspecting the Python environment
#   math       — sine, pi, and other mathematical functions
#   json       — saving/loading data in JSON (JavaScript Object Notation) format
#   csv        — reading and writing comma-separated value files
#   tempfile   — creating temporary files that are auto-cleaned up
#   datetime   — getting today's date and the current time
#   threading  — running tasks in the background without freezing the GUI
#   tkinter    — Python's built-in GUI (Graphical User Interface) toolkit

import os, sys, math, json, csv, tempfile, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading

# ── Dependency check ──────────────────────────────────────────────────────────
# The code below uses a try/except block — a key Python error-handling pattern.
# "try" runs some code; if it raises an ImportError (library not installed),
# the "except" block catches it and records the missing package name.
# This way the program gives a friendly error message instead of crashing.
missing = []
try:
    # matplotlib  — the main plotting library; used for all four charts
    # numpy       — fast numerical arrays; used to build the surface grid
    # Axes3D      — the 3-D subplot toolkit inside matplotlib
    import matplotlib
    matplotlib.use("Agg")           # "Agg" = non-interactive PNG renderer
                                    # We switch to TkAgg later for the live 3-D window
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D  # noqa: F401 — registers the 3D projection
    import numpy as np
except ImportError:
    missing.append("matplotlib numpy")
try:
    # reportlab — professional PDF creation library
    # SimpleDocTemplate  — the main PDF document object
    # Paragraph/Table    — text and table elements that flow across pages
    # PageBreak          — forces a new page in the PDF
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
        Table, TableStyle, PageBreak, HRFlowable
    )
except ImportError:
    missing.append("reportlab")

# Pillow (PIL) is optional — it lets us show chart images inside the preview
# window.  If it is not installed the preview still works, just without images.
PIL_AVAILABLE = False
try:
    from PIL import Image as PILImage, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    pass

# If any required packages are missing, show a clear error and quit.
# root.withdraw() hides the blank Tk window that would otherwise flash up.
if missing:
    root = tk.Tk(); root.withdraw()
    messagebox.showerror("Missing packages",
        f"Please install: pip install {' '.join(missing)}\n\nThen re-run.")
    sys.exit(1)

# =============================================================================
# SECTION 2 — COLOUR PALETTE & CONSTANTS
# =============================================================================
# Constants are values that never change while the program runs.
# Defining them once at the top means you only need to change a colour
# or measurement in ONE place — not hunt through thousands of lines.
#
# ── Grid coordinates ──────────────────────────────────────────────────────────
# X_VALS: the 7 column positions across the horse's back (left → right),
#         measured in mm from the dorsal midline (spine).
#         Negative = horse's left side; positive = horse's right side.
# Y_VALS: the 6 row positions front-to-back along the spine,
#         measured in mm from the origin (approx. 50 mm behind withers).
#         Zero = origin row; negative values head toward the loin/tail.
# X_LABELS / Y_LABELS: human-readable strings like "+50", "-200"
#         The f-string format spec ":+d" always shows the sign (+ or -).
X_VALS   = [-150, -100, -50, 0, 50, 100, 150]
Y_VALS   = [0, -100, -200, -300, -400, -500]
X_LABELS = [f"{x:+d}" for x in X_VALS]   # list comprehension — short for a for-loop
Y_LABELS = [f"{y:+d}" for y in Y_VALS]

# ── Colour palette (hex codes) ────────────────────────────────────────────────
# Colours are stored as hex strings like "#0C447C".
# Hex colours describe red, green, blue intensities using base-16 digits (0–F).
# Format:  #RRGGBB  where 00=none, FF=maximum intensity.
# Examples:  #FF0000 = pure red,  #FFFFFF = white,  #000000 = black
NAVY     = "#0C447C";  NAVY_DK  = "#082F57"   # deep blue header colours
STEEL    = "#185FA5";  STEEL_LT = "#2B78C8"   # medium blue accents
TEAL     = "#0F6E56";  TEAL_DK  = "#0A4F3E"   # green-blue for positive data
AMBER    = "#BA7517";  AMBER_DK = "#8F5A10"   # warm gold for origin / save buttons
CORAL    = "#993C1D";  PURPLE   = "#5B2D8E"   # warning red / interactive 3-D button
BG       = "#F2F1EC";  BG_DARK  = "#E8E6DF"   # parchment backgrounds
PANEL_BG = "#FAFAF7"                           # very light panel background
LT_BLUE  = "#E6F1FB";  LT_TEAL  = "#E1F5EE"   # light cell backgrounds (positive Z)
LT_CORAL = "#FAECE7";  LT_AMBER = "#FAEEDA"   # light cell backgrounds (negative Z)
LT_PURP  = "#EDE8F5"                           # light purple tint
MID_GRAY = "#D3D1C7";  DK_GRAY  = "#444441"   # borders and secondary text
WHITE    = "#FFFFFF";  DARK_TEXT= "#2C2C2A"   # pure white / near-black body text

# Axis colours — match the physical reference photo (horse_axes.png)
X_AXIS_COL = "#E84040"   # red  = lateral axis
Y_AXIS_COL = "#40C040"   # green = longitudinal axis
Z_AXIS_COL = "#6090FF"   # blue  = vertical axis
GREEN_OK   = "#1A7A3A"   # success / save confirmation colour

# __file__ gives us this script's own file path.
# os.path.abspath converts relative to absolute, os.path.dirname strips the filename.
# Result: SCRIPT_DIR is the folder where horse_measure.py lives.
# ASSETS_DIR is the assets/ subfolder inside that folder — horse_axes.png lives there.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(SCRIPT_DIR, "assets")

# =============================================================================
# SECTION 3 — DATA MODEL & FORMULA
# =============================================================================
# The horse's back surface is modelled as a 6×7 grid of Z heights.
# Each grid point is identified by its (X, Y) position; the Z value is
# what the user measures and enters.
#
# DEFAULT Z VALUES — the formula below gives a mathematically plausible
# saddle-region shape so the program is usable before real measurements
# are collected.  Real measurements will replace these defaults.
#
# The formula uses:
#   math.sin    — creates the characteristic front-to-back hollow
#   math.pi     — ensures one full wave fits over the Y range (0 to -500 mm)
#   (x/150)**2  — parabolic term that makes the surface higher at the
#                 centre (spine) and lower at the sides
#   math.exp    — damps the lateral drop-off near the withers row
# The final "+ 5" is a constant offset so default values are all slightly
# above zero, giving visible green cells before any measurements are entered.

def z_formula(x, y):
    """
    Calculate a default Z height (mm) for grid point (x, y).

    Parameters
    ----------
    x : int — lateral position in mm (-150 to +150); 0 = spine
    y : int — longitudinal position in mm (0 to -500); 0 = origin row

    Returns
    -------
    int — rounded Z height in mm
    """
    # Normalise y to the range 0→1 so the sine fits neatly over the grid.
    # Dividing by -500 flips the sign because Y values are negative.
    yn = y / -500.0

    # -18 * sin(π * yn)  creates the front-to-back dip (hollow under the saddle).
    # +4 * yn            tilts the surface slightly upward toward the tail.
    # -30 * (x/150)^2   adds the lateral parabola (higher at spine, lower at sides).
    # -5  * (x/150)^2 * exp(-yn*3)  softens the lateral drop near the withers.
    return round(-18.0*math.sin(math.pi*yn) + 4.0*yn
                 - 30.0*(x/150.0)**2
                 - 5.0*(x/150.0)**2*math.exp(-yn*3))

# Build the full 6×7 grid of default Z values using a *nested list comprehension*.
# Outer loop: each row (Y value, 6 rows)
# Inner loop: each column (X value, 7 columns)
# The result is a list of 6 lists, each containing 7 integers.
# We add 5 to every value for the slight positive offset described above.
DEFAULT_Z = [[z_formula(x, y) + 5 for x in X_VALS] for y in Y_VALS]

# ── Cell colour helpers ───────────────────────────────────────────────────────
# These two functions map a Z value to a background colour and text colour
# so the data-entry grid is easy to read at a glance.
# Note the use of a *ternary expression* (the Python equivalent of if/else in
# a single line):   value_if_true  if  condition  else  value_if_false

def cell_bg(z):
    """Return background hex colour for a grid cell based on its Z value."""
    try:
        z = float(z)   # guard against non-numeric strings
    except (ValueError, TypeError):
        return "#FFCCCC"   # pink = invalid (can't be converted to a number)
    return LT_TEAL if z > 0 else (LT_CORAL if z < -15 else LT_AMBER)
    # Green background  → Z is positive (back above origin)
    # Amber background  → Z is between -15 and 0 (near origin)
    # Red background    → Z is below -15 (significant dip)

def cell_fg(z):
    """Return foreground (text) hex colour for a grid cell based on its Z value."""
    try:
        z = float(z)
    except (ValueError, TypeError):
        return CORAL
    return TEAL_DK if z > 0 else (CORAL if z < -15 else AMBER_DK)

# ── Button helpers ────────────────────────────────────────────────────────────

def _darken(hex_color, amount=0.15):
    """
    Return a darker version of a hex colour — used for button hover effects.

    How it works:
      1. Strip the '#' prefix
      2. Split the remaining 6 characters into three 2-digit hex pairs (R, G, B)
      3. Convert each pair from base-16 to an integer (0–255)
      4. Multiply each channel by (1 - amount) to reduce brightness
      5. Convert back to hex and rejoin with '#'
    """
    h = hex_color.lstrip("#")
    r,g,b = [int(h[i:i+2],16) for i in (0,2,4)]   # int(x, 16) = base-16 → decimal
    return "#{:02x}{:02x}{:02x}".format(
        max(0,int(r*(1-amount))),   # max(0,...) prevents negative channel values
        max(0,int(g*(1-amount))),
        max(0,int(b*(1-amount))))

def make_styled_button(parent, text, bg, command, fg=WHITE,
                       font=("Helvetica",12,"bold"), padx=12, pady=6):
    """
    Create and return a flat, colour-coded tkinter Button with hover effects.

    Parameters
    ----------
    parent  : tk widget  — the container the button is placed inside
    text    : str        — button label
    bg      : str        — normal background colour (hex)
    command : callable   — function to run when the button is clicked
    fg      : str        — text colour (default white)
    font    : tuple      — (family, size, weight) font descriptor
    padx/pady : int      — horizontal/vertical internal padding in pixels

    Technique:  bind() attaches event-handler functions to the button.
    "<Enter>" fires when the mouse moves over the widget.
    "<Leave>" fires when the mouse moves away.
    lambda e: btn.config(bg=hover)  is an anonymous function that changes
    the background colour, creating the hover effect without a named function.
    """
    hover = _darken(bg, 0.15)   # compute the darker shade once
    btn = tk.Button(parent, text=text, bg=bg, fg=fg,
                    activebackground=hover, activeforeground=fg,
                    font=font, relief="flat", bd=0,
                    padx=padx, pady=pady, cursor="hand2", command=command)
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn

# =============================================================================
# SECTION 4 — STATIC CHART GENERATORS
# =============================================================================
# These four functions each produce one PNG chart image and return the
# temporary file path.  They all use the "Agg" (non-interactive) matplotlib
# backend so they can run safely on a background thread without touching
# the GUI.  The PNG files are later embedded in the PDF and shown in the
# preview window.
#
# Key NumPy / matplotlib concepts used here:
#   np.array()      — converts a Python list into a fast NumPy array
#   np.meshgrid()   — creates a 2-D coordinate grid from 1-D axis arrays
#                     (think: every combination of X and Y)
#   ax.plot_surface — draws a coloured 3-D surface using the grid + Z values
#   cmap="RdYlGn_r" — a built-in colour map: red=low, yellow=mid, green=high
#                     (reversed with _r so green=high, red=low)
#   bbox_inches="tight" — crops whitespace from the saved image

def _save_fig(fig, dpi=130):
    """
    Save a matplotlib Figure object to a temporary PNG file and return the path.

    Parameters
    ----------
    fig : matplotlib.figure.Figure — the figure to save
    dpi : int — dots per inch (resolution).  130 = good quality for PDF.

    How tempfile works:
    NamedTemporaryFile creates a file with a unique random name in the
    system's temp folder.  delete=False means the file is NOT automatically
    deleted when closed — we need it to stay around until the PDF is built.
    plt.close(fig) frees the memory used by the figure after saving.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.close()
    fig.savefig(tmp.name, format="png", dpi=dpi,
                bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    return tmp.name

def make_grid(Z_DATA):
    """
    Convert the 6×7 Python list of Z values into NumPy arrays and a meshgrid.

    Returns
    -------
    xa  : 1-D array of X positions  shape (7,)
    ya  : 1-D array of Y positions  shape (6,)
    za  : 2-D array of Z values     shape (6, 7)
    Xg  : 2-D X coordinates grid    shape (6, 7)  — from meshgrid
    Yg  : 2-D Y coordinates grid    shape (6, 7)  — from meshgrid

    Why meshgrid?
    plot_surface() needs a 2-D grid where every cell knows both its X AND Y
    coordinate.  np.meshgrid(xa, ya) "broadcasts" the 1-D arrays into 2-D
    arrays that match the shape of za, so every (Xg[i,j], Yg[i,j], za[i,j])
    is a complete 3-D point.
    """
    xa,ya = np.array(X_VALS,float), np.array(Y_VALS,float)
    za    = np.array(Z_DATA,float)
    Xg,Yg = np.meshgrid(xa,ya)
    return xa,ya,za,Xg,Yg

def chart_a_static(Z_DATA):
    """
    Chart A — True 3-D XYZ Surface (static PNG version for PDF and preview).

    This is the most visually striking chart: a coloured 3-D surface that
    shows the shape of the horse's back from a tilted perspective.

    Steps:
      1. Build the grid with make_grid()
      2. Create a figure with a 3-D subplot (projection='3d')
      3. Draw the surface with plot_surface()
      4. Overlay scatter dots at each data point so individual measurements
         are visible through the surface
      5. Add a colour bar, axis labels, title, and legend
      6. Set the initial viewing angle: elev=28° up, azim=-50° rotation
      7. Save to a temp PNG and return the path
    """
    xa,ya,za,Xg,Yg = make_grid(Z_DATA)
    fig = plt.figure(figsize=(10,7))
    ax  = fig.add_subplot(111, projection="3d")   # "111" = 1 row, 1 col, subplot 1
    surf = ax.plot_surface(Xg,Yg,za, cmap="RdYlGn_r",
                           edgecolor="#555", linewidth=0.4,
                           alpha=0.92, antialiased=True)
    # Scatter dots on the surface so individual grid points are visible
    ax.scatter(Xg.ravel(),Yg.ravel(),za.ravel(),   # .ravel() flattens 2-D → 1-D
               color="#111", s=22, zorder=5, label="Grid points")
    # Star marker at the origin (0,0,0) for easy visual reference
    ax.scatter([0],[0],[0], color=AMBER, s=140, marker="*",
               zorder=6, label="Origin (0,0,0)")
    fig.colorbar(surf,ax=ax,shrink=0.5,aspect=12,
                 pad=0.08).set_label("Z height (mm)",fontsize=12)
    # Unicode arrows in axis labels: \u2190 = ←,  \u2192 = →,  \u2191 = ↑
    ax.set_xlabel("X (mm)  \u2190 left | right \u2192",fontsize=12,labelpad=8)
    ax.set_ylabel("Y (mm)  \u2190 tail | withers \u2192",fontsize=12,labelpad=8)
    ax.set_zlabel("Z (mm)  \u2191 up",fontsize=12,labelpad=8)
    ax.set_xticks(X_VALS); ax.set_xticklabels([f"{v:+d}" for v in X_VALS],fontsize=12)
    ax.set_yticks(Y_VALS); ax.set_yticklabels([f"{v:+d}" for v in Y_VALS],fontsize=12)
    ax.set_title("Chart A  \u2014  True 3-D XYZ Surface\n"
                 "Origin = 50 mm behind withers  |  all values in mm",
                 fontsize=12, fontweight="bold", color=NAVY, pad=14)
    ax.view_init(elev=28, azim=-50)   # camera angle: 28° above horizon, -50° rotation
    ax.legend(loc="upper right", fontsize=12, framealpha=0.7)
    ax.set_facecolor(BG); fig.patch.set_facecolor(WHITE)
    return _save_fig(fig)

def chart_b(Z_DATA):
    """
    Chart B — Topographic Contour Map (bird's-eye / top-down view).

    A contour map shows height using colour bands and contour lines,
    just like a geographical topographic map.  Darker green = higher Z;
    red/orange = lower Z.

    contourf() — filled contour regions (colour bands)
    contour()  — contour line outlines drawn on top in black (alpha=0.5 = 50% transparent)
    levels=14  — number of distinct height bands to draw
    """
    xa,ya,za,Xg,Yg = make_grid(Z_DATA)
    fig,ax = plt.subplots(figsize=(8,6)); fig.patch.set_facecolor(WHITE)
    cf = ax.contourf(Xg,Yg,za, levels=14, cmap="RdYlGn_r")   # filled colour regions
    ax.contour(Xg,Yg,za, levels=14, colors="black", linewidths=0.4, alpha=0.5)
    fig.colorbar(cf,ax=ax,label="Z height (mm)").ax.tick_params(labelsize=12)
    ax.scatter(Xg.ravel(),Yg.ravel(), color="black", s=18, zorder=5, label="Grid points")
    ax.scatter([0],[0], color=AMBER, s=120, marker="*", zorder=6, label="Origin (0,0,0)")
    ax.set_xlabel("X (mm)   \u2190 left  |  right \u2192",fontsize=12)
    ax.set_ylabel("Y (mm)   \u2190 tail  |  withers \u2192",fontsize=12)
    ax.set_xticks(X_VALS); ax.set_yticks(Y_VALS)
    ax.set_title("Chart B  \u2014  Topographic Contour Map\n"
                 "Colour shows height; lines = equal-height contours",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(fontsize=12, loc="lower right")
    ax.set_facecolor(BG); fig.tight_layout()
    return _save_fig(fig)

def chart_c(Z_DATA):
    """
    Chart C — Lateral Cross-Section Profiles.

    Each line on this chart is a "slice" across the horse's back from left to
    right at one Y (front-to-back) position.  Six lines, one per row.

    plt.cm.viridis(np.linspace(0.15, 0.9, n)) generates n evenly-spaced
    colours from the 'viridis' colour map, giving each row a distinct colour.

    ax.axhline(0) draws the Z=0 reference line so you can easily see which
    parts of the back are above or below the origin level.
    """
    xa,ya,za,Xg,Yg = make_grid(Z_DATA)
    fig,ax = plt.subplots(figsize=(9,5))
    fig.patch.set_facecolor(WHITE); ax.set_facecolor(BG)
    # Generate one distinct colour per row using the viridis colour map
    clrs = plt.cm.viridis(np.linspace(0.15,0.9,len(Y_VALS)))
    for ri,y in enumerate(Y_VALS):
        # za[ri,:] = row ri, all columns → Z values across the back at this Y
        ax.plot(X_VALS, za[ri,:], marker="o", markersize=5,
                linewidth=2, color=clrs[ri], label=f"Y = {y:+d} mm")
    ax.axhline(0, color="#888", linewidth=0.8, linestyle="--", alpha=0.6)
    ax.set_xlabel("X position (mm)   \u2190 left  |  right \u2192",fontsize=12)
    ax.set_ylabel("Z height (mm)",fontsize=12); ax.set_xticks(X_VALS)
    ax.set_title("Chart C  \u2014  Lateral Cross-Section Profiles\n"
                 "Each line = one Y position across the width of the back",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(fontsize=12, loc="lower center", ncol=3, framealpha=0.8)
    ax.grid(True, alpha=0.3); fig.tight_layout()
    return _save_fig(fig)

def chart_d(Z_DATA):
    """
    Chart D — Longitudinal Spine Profile (X=0 column only).

    This chart isolates the dorsal midline (spine) and shows how the
    back rises and falls from withers (Y=0) to loin (Y=-500).

    za[:,3] — NumPy slice: all rows, column index 3 (which is X=0 in X_VALS).
    fill_between() shades the area under the line for visual emphasis.
    ax.annotate() adds the numeric Z value above each data point.
    """
    za = np.array(Z_DATA,float)
    spine_z = za[:,3]   # column 3 = X=0 (the spine / dorsal midline)
    fig,ax = plt.subplots(figsize=(8,5))
    fig.patch.set_facecolor(WHITE); ax.set_facecolor(BG)
    ax.plot(Y_VALS, spine_z, marker="o", markersize=8,
            linewidth=2.5, color=NAVY, label="Z at X=0 (spine)")
    ax.fill_between(Y_VALS, spine_z, alpha=0.15, color=NAVY)
    ax.axhline(0, color="#888", linewidth=0.8, linestyle="--",
               alpha=0.6, label="Z = 0 reference")
    # Annotate each point with its Z value, offset 8 pixels above the dot
    for y,z in zip(Y_VALS, spine_z):
        ax.annotate(f"{int(z):+d}", (y,z), textcoords="offset points",
                    xytext=(0,8), ha="center", fontsize=12, color=NAVY)
    ax.set_xlabel("Y position (mm)   \u2190 tail  |  withers \u2192",fontsize=12)
    ax.set_ylabel("Z height (mm)",fontsize=12); ax.set_xticks(Y_VALS)
    ax.set_title("Chart D  \u2014  Longitudinal Spine Profile  (X=0, dorsal midline)\n"
                 "Shows the front-to-back hollow that a saddle must bridge",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(fontsize=12); ax.grid(True, alpha=0.3); fig.tight_layout()
    return _save_fig(fig)

def generate_all_charts(Z_DATA):
    """
    Convenience wrapper: generate all four charts and return their file paths.
    Returns a tuple: (path_a, path_b, path_c, path_d)
    """
    return chart_a_static(Z_DATA), chart_b(Z_DATA), chart_c(Z_DATA), chart_d(Z_DATA)

# =============================================================================
# SECTION 5 — INTERACTIVE 3-D CHART
# =============================================================================

def open_interactive_3d(Z_DATA):
    """
    Launch Chart A in a live, mouse-rotatable matplotlib window.

    ── Why is this separate from chart_a_static()? ──
    The static charts use the "Agg" backend — a non-interactive renderer that
    writes directly to PNG files.  Agg has no GUI window and cannot respond
    to mouse events.  To get a live rotatable window we need "TkAgg", which
    integrates matplotlib with tkinter so the window appears on screen.

    ── The backend-switching trick ──
    1.  Save the current backend (Agg) so we can restore it afterward.
    2.  Switch to TkAgg with matplotlib.use("TkAgg").
    3.  importlib.reload(plt) forces matplotlib.pyplot to re-initialise with
        the new backend — without this, plt still uses the old Agg backend.
    4.  After plt.show(block=False) the window is visible and interactive.
        block=False means the function returns immediately; the main app
        window stays responsive while the 3-D window is open.
    5.  Restore the Agg backend so subsequent PDF / preview generation works.

    ── Why must this run on the main thread? ──
    GUI toolkits (tkinter, TkAgg) require all window creation and event
    handling to happen on the main thread.  This function is called directly
    from a button click, which always runs on the main thread.
    """
    import matplotlib
    orig_backend = matplotlib.get_backend()   # remember current backend (Agg)

    try:
        matplotlib.use("TkAgg")               # switch to interactive backend
        import importlib, matplotlib.pyplot as _plt
        importlib.reload(_plt)                # re-initialise pyplot with TkAgg
    except Exception:
        # TkAgg is unavailable on some systems (e.g. headless servers)
        matplotlib.use(orig_backend)
        messagebox.showwarning("Interactive 3-D",
            "Could not open interactive window (TkAgg backend unavailable).\n"
            "Use 'Preview Charts' for a static version.")
        return

    xa,ya,za,Xg,Yg = make_grid(Z_DATA)
    fig = _plt.figure(figsize=(11,8))
    # Set the window title bar text using the figure manager
    fig.canvas.manager.set_window_title(
        "Chart A — Interactive 3-D Surface  (drag to rotate, scroll to zoom)")
    ax = fig.add_subplot(111, projection="3d")
    surf = ax.plot_surface(Xg,Yg,za, cmap="RdYlGn_r",
                           edgecolor="#555", linewidth=0.4,
                           alpha=0.92, antialiased=True)
    ax.scatter(Xg.ravel(),Yg.ravel(),za.ravel(),
               color="#111", s=22, zorder=5, label="Grid points")
    ax.scatter([0],[0],[0], color=AMBER, s=200,
               marker="*", zorder=6, label="Origin (0,0,0)")
    fig.colorbar(surf,ax=ax,shrink=0.5,aspect=12,
                 pad=0.08).set_label("Z height (mm)",fontsize=12)
    ax.set_xlabel("X (mm)  \u2190 left | right \u2192",fontsize=12,labelpad=8)
    ax.set_ylabel("Y (mm)  \u2190 tail | withers \u2192",fontsize=12,labelpad=8)
    ax.set_zlabel("Z (mm)  \u2191 up",fontsize=12,labelpad=8)
    ax.set_xticks(X_VALS); ax.set_xticklabels([f"{v:+d}" for v in X_VALS],fontsize=12)
    ax.set_yticks(Y_VALS); ax.set_yticklabels([f"{v:+d}" for v in Y_VALS],fontsize=12)
    ax.set_title("Chart A  \u2014  Interactive 3-D XYZ Surface\n"
                 "Click and drag to rotate  \u00b7  Scroll to zoom  \u00b7  "
                 "Origin = 50 mm behind withers",
                 fontsize=12, fontweight="bold", color=NAVY, pad=14)
    ax.view_init(elev=28, azim=-50)
    ax.legend(loc="upper right", fontsize=12, framealpha=0.7)
    ax.set_facecolor(BG); fig.patch.set_facecolor(WHITE)

    # fig.text() places a text annotation in figure coordinates (0–1).
    # (0.5, 0.01) = horizontally centred, near the bottom edge.
    fig.text(0.5, 0.01,
             "Tip: left-click drag = rotate  |  right-click drag = zoom  |  "
             "middle-click drag = pan",
             ha="center", fontsize=11, color=DK_GRAY)

    _plt.show(block=False)   # show window without blocking the main GUI loop

    # Restore the Agg backend so the PDF / preview still work after this
    try:
        matplotlib.use(orig_backend)
        import importlib
        importlib.reload(plt)
    except Exception:
        pass

# =============================================================================
# SECTION 6 — PDF BUILDER
# =============================================================================
# ReportLab uses a "flowable" model: you build a list called 'story' where
# each item is a Paragraph, Table, Image, Spacer, or PageBreak.
# doc.build(story) then lays everything out automatically across pages,
# just like a word processor.
#
# Key ReportLab concepts:
#   ParagraphStyle  — defines font, size, colour, alignment for a text block
#   TableStyle      — defines borders, backgrounds, padding for a table cell
#   colWidths       — list of column widths (W = total usable page width)
#   mm              — a unit helper: 18*mm = 18 millimetres in ReportLab points
#   PageBreak()     — inserts a hard page break into the story
#   KeepTogether()  — wraps items so they stay on the same page if possible

def build_pdf(Z_DATA, chart_paths, output_path, horse_name="", meas_date=""):
    path_a, path_b, path_c, path_d = chart_paths

    RL_NAVY     = colors.Color(0x0C/255,0x44/255,0x7C/255)
    RL_STEEL    = colors.Color(0x18/255,0x5F/255,0xA5/255)
    RL_GRAY     = colors.Color(0xD3/255,0xD1/255,0xC7/255)
    RL_LT_BLUE  = colors.Color(0xE6/255,0xF1/255,0xFB/255)
    RL_LT_TEAL  = colors.Color(0xE1/255,0xF5/255,0xEE/255)
    RL_LT_CORAL = colors.Color(0xFA/255,0xEC/255,0xE7/255)
    RL_LT_AMBER = colors.Color(0xFA/255,0xEE/255,0xDA/255)
    RL_AMBER    = colors.Color(0xBA/255,0x75/255,0x17/255)

    def rl_cell_color(z):
        try: z = float(z)
        except (ValueError, TypeError): return colors.pink
        return RL_LT_TEAL if z>0 else (RL_LT_CORAL if z<-15 else RL_LT_AMBER)

    doc = SimpleDocTemplate(output_path, pagesize=A4,
        leftMargin=18*mm, rightMargin=18*mm,
        topMargin=18*mm, bottomMargin=18*mm,
        title="Horse Measure Coordinate Report")
    W = doc.width
    styles = getSampleStyleSheet()

    title_sty   = ParagraphStyle("T",  parent=styles["Title"],
        fontSize=24, textColor=RL_NAVY, spaceAfter=6,
        alignment=TA_CENTER, fontName="Helvetica-Bold")
    sub_sty     = ParagraphStyle("S",  parent=styles["Normal"],
        fontSize=12, textColor=RL_STEEL, spaceAfter=3, alignment=TA_CENTER)
    section_sty = ParagraphStyle("SEC",parent=styles["Heading2"],
        fontSize=13, textColor=RL_NAVY, spaceBefore=10, spaceAfter=4,
        fontName="Helvetica-Bold")
    caption_sty = ParagraphStyle("C",  parent=styles["Normal"],
        fontSize=12, textColor=RL_STEEL, alignment=TA_CENTER, spaceAfter=8)

    story = []
    story.append(Spacer(1,10*mm))
    story.append(Paragraph("Horse Measure Region", title_sty))
    story.append(Paragraph("3-D Coordinate Dataset &amp; Surface Analysis", sub_sty))
    story.append(Spacer(1,4*mm))

    name_display = horse_name.strip() if horse_name.strip() else "\u2014"
    date_display = meas_date.strip()  if meas_date.strip()  else "\u2014"
    gen_ts = datetime.datetime.now().strftime("%d %B %Y  %H:%M")

    info_data = [["Horse Name:",       name_display],
                 ["Measurement Date:", date_display],
                 ["Report Generated:", gen_ts]]
    info_table = Table(info_data, colWidths=[W*0.38, W*0.62])
    info_table.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(0,-1), RL_NAVY),
        ("TEXTCOLOR",     (0,0),(0,-1), colors.white),
        ("FONTNAME",      (0,0),(0,-1), "Helvetica-Bold"),
        ("BACKGROUND",    (1,0),(1,0),  RL_LT_AMBER),
        ("TEXTCOLOR",     (1,0),(1,0),  RL_AMBER),
        ("FONTNAME",      (1,0),(1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (1,0),(1,0),  13),
        ("BACKGROUND",    (1,1),(1,-1), RL_LT_BLUE),
        ("TEXTCOLOR",     (1,1),(1,-1), RL_NAVY),
        ("FONTNAME",      (1,1),(1,-1), "Helvetica"),
        ("FONTSIZE",      (0,0),(-1,-1),12),
        ("GRID",          (0,0),(-1,-1),0.5, RL_GRAY),
        ("VALIGN",        (0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1),7),
        ("BOTTOMPADDING", (0,0),(-1,-1),7),
        ("LEFTPADDING",   (0,0),(-1,-1),10),
    ]))
    story.append(info_table)
    story.append(HRFlowable(width="100%",thickness=2,color=RL_NAVY,
                             spaceAfter=8,spaceBefore=6))

    horse_img_path = os.path.join(ASSETS_DIR, "horse_axes.png")
    if os.path.exists(horse_img_path):
        story.append(Paragraph("Coordinate System Reference", section_sty))
        hi = RLImage(horse_img_path)
        hi.drawWidth  = W*0.70
        hi.drawHeight = hi.imageHeight*(W*0.70/hi.imageWidth)
        story.append(hi); story.append(Spacer(1,3*mm))

    story.append(Paragraph("Axis Definitions", section_sty))
    guide = [
        ["Axis","Colour","Direction","Range","Description"],
        ["X","Red","Left \u2190 Right","-150 to +150 mm","Lateral (side-to-side)"],
        ["Y","Green","Withers \u2190 Tail","0 to -500 mm","Longitudinal (front-to-back)"],
        ["Z","Blue","Down / Up","varies","Height above/below origin"],
    ]
    gt = Table(guide, colWidths=[W*0.06,W*0.10,W*0.22,W*0.22,W*0.40])
    gt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,0), RL_NAVY),
        ("TEXTCOLOR",     (0,0),(-1,0), colors.white),
        ("FONTNAME",      (0,0),(-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0),(-1,-1),12),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[RL_LT_BLUE,colors.white]),
        ("GRID",          (0,0),(-1,-1),0.4,RL_GRAY),
        ("VALIGN",        (0,0),(-1,-1),"MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1),4),
        ("BOTTOMPADDING", (0,0),(-1,-1),4),
        ("LEFTPADDING",   (0,0),(-1,-1),6),
    ]))
    story.append(gt); story.append(Spacer(1,6*mm))

    story.append(Paragraph("Z-Height Data Table (mm)", section_sty))
    tdata = [["Y \\ X"]+[f"X={x:+d}" for x in X_VALS]]
    for ri,y in enumerate(Y_VALS):
        tdata.append([f"Y={y:+d}"]+[str(Z_DATA[ri][ci]) for ci in range(len(X_VALS))])
    cw = W/(len(X_VALS)+1)
    zt = Table(tdata, colWidths=[cw]*(len(X_VALS)+1))
    ts_cmds = [
        ("BACKGROUND",(0,0),(-1,0),RL_NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
        ("BACKGROUND",(0,1),(0,-1),RL_STEEL),("TEXTCOLOR",(0,1),(0,-1),colors.white),
        ("FONTNAME",(0,1),(0,-1),"Helvetica-Bold"),
        ("FONTSIZE",(0,0),(-1,-1),12),("ALIGN",(0,0),(-1,-1),"CENTER"),
        ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("GRID",(0,0),(-1,-1),0.4,RL_GRAY),
        ("TOPPADDING",(0,0),(-1,-1),3),("BOTTOMPADDING",(0,0),(-1,-1),3),
    ]
    for ri in range(len(Y_VALS)):
        for ci in range(len(X_VALS)):
            ts_cmds.append(("BACKGROUND",(ci+1,ri+1),(ci+1,ri+1),
                            rl_cell_color(Z_DATA[ri][ci])))
    zt.setStyle(TableStyle(ts_cmds))
    story.append(zt); story.append(Spacer(1,4*mm))

    flat = []
    for r in range(len(Y_VALS)):
        for c in range(len(X_VALS)):
            try: flat.append(float(Z_DATA[r][c]))
            except (ValueError, TypeError): pass
    if flat:
        stats = [[f"Min Z: {min(flat):.1f} mm", f"Max Z: {max(flat):.1f} mm",
                  f"Mean Z: {sum(flat)/len(flat):.1f} mm",
                  f"Points: {len(flat)}", "X span: 300 mm", "Y span: 500 mm"]]
        st = Table(stats, colWidths=[W/6]*6)
        st.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,-1),RL_LT_BLUE),
            ("FONTNAME",(0,0),(-1,-1),"Helvetica-Bold"),
            ("FONTSIZE",(0,0),(-1,-1),12),("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("GRID",(0,0),(-1,-1),0.4,RL_GRAY),
            ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4),
            ("TEXTCOLOR",(0,0),(-1,-1),RL_NAVY),
        ]))
        story.append(st)

    for img_path, title, caption in [
        (path_a,"Chart A \u2014 True 3-D XYZ Surface",
         "Perspective 3-D surface. Green=high, red=low. Amber star=origin."),
        (path_b,"Chart B \u2014 Topographic Contour Map",
         "Bird's-eye view. Each colour band = equal-height zone."),
        (path_c,"Chart C \u2014 Lateral Cross-Section Profiles",
         "Z profile across the back (left to right) at each Y position."),
        (path_d,"Chart D \u2014 Longitudinal Spine Profile (X=0)",
         "Z height along the spine from withers (Y=0) to loin (Y=-500 mm)."),
    ]:
        story.append(PageBreak())
        story.append(Paragraph(title, section_sty))
        story.append(HRFlowable(width="100%",thickness=1,color=RL_STEEL,spaceAfter=6))
        img = RLImage(img_path)
        iw,ih = img.imageWidth, img.imageHeight
        img.drawWidth=W; img.drawHeight=ih*(W/iw)
        max_h = doc.height*0.80
        if img.drawHeight>max_h:
            s=max_h/img.drawHeight; img.drawWidth*=s; img.drawHeight*=s
        story.append(img); story.append(Spacer(1,4*mm))
        story.append(Paragraph(caption, caption_sty))

    doc.build(story)

# =============================================================================
# SECTION 7 — SCROLLABLE FRAME HELPER CLASS
# =============================================================================
# tkinter frames cannot scroll by themselves.  To make scrollable content
# we use the "canvas trick":
#
#   1. Create a Canvas widget (an infinite drawing surface)
#   2. Attach a vertical Scrollbar to it
#   3. Create a plain Frame (self.inner) INSIDE the canvas using
#      canvas.create_window() — this embeds the frame as a canvas item
#   4. When self.inner's size changes (<Configure> event), update the
#      canvas scrollregion so the scrollbar reflects the full content height
#   5. When the canvas is resized (<Configure>), update the embedded
#      window's width to match so content fills the available space
#
# This class is reused by the Instructions tab, making it easy to add as
# much content as needed without worrying about the window height.

class ScrollableFrame(tk.Frame):
    """
    A tkinter Frame with a built-in vertical scrollbar.

    Usage:
        sf = ScrollableFrame(parent)
        sf.pack(fill="both", expand=True)
        # Add widgets to sf.inner (NOT to sf directly)
        tk.Label(sf.inner, text="Hello").pack()
    """
    def __init__(self, parent, bg=BG, **kwargs):
        super().__init__(parent, bg=bg, **kwargs)   # initialise the outer Frame
        # Canvas: the actual scrollable surface
        canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        # Scrollbar: the vertical slider on the right
        sb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        # self.inner: the real Frame where you add your widgets
        self.inner = tk.Frame(canvas, bg=bg)
        # Link scrollbar to canvas
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        # Embed self.inner inside the canvas
        win = canvas.create_window((0,0), window=self.inner, anchor="nw")
        # When inner frame's content changes size, recalculate scroll region
        self.inner.bind("<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        # When canvas is resized, stretch inner frame to match
        canvas.bind("<Configure>",
            lambda e: canvas.itemconfig(win, width=e.width))
        # Mouse wheel scrolling (Windows: e.delta; macOS uses different values)
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

# =============================================================================
# SECTION 8 — MAIN APPLICATION CLASS (HorseMeasureApp)
# =============================================================================
# HorseMeasureApp inherits from tk.Tk — it IS the main window.
# Inheriting from tk.Tk means we can call self.configure(), self.title(),
# self.mainloop() etc. directly on our own object.
#
# ── Object-Oriented Programming recap ────────────────────────────────────────
# A class bundles data (attributes) and behaviour (methods) together.
# self refers to the specific instance (object) that a method is called on.
# __init__ is the constructor — it runs once when the object is created
# and sets up all the initial state.
#
# ── Event-driven programming ─────────────────────────────────────────────────
# Unlike a regular script that runs top-to-bottom, a GUI program spends most
# of its time waiting.  When the user clicks, types, or resizes a window,
# tkinter fires an "event" and calls the function you registered for it.
# app.mainloop() starts this event loop — it runs until the window is closed.

class HorseMeasureApp(tk.Tk):
    """
    The main application window for the Horse Measure Tool.

    Responsibilities:
      - Build and manage the four-tab notebook interface
      - Own the 42 StringVar objects that store the Z data grid
      - Wire up all button commands to their handler methods
      - Coordinate chart generation, PDF saving, and file I/O
    """

    def __init__(self):
        super().__init__()   # call tk.Tk's constructor to create the window
        self.title("Horse Measure \u2014 3D Coordinate Entry & Report Generator  v5")
        self.configure(bg=BG)
        self.minsize(980, 700)   # prevent the window from being made too small

        # ── StringVar grid ────────────────────────────────────────────────────
        # tk.StringVar is a special tkinter variable that can be linked to a
        # widget.  When the StringVar's value changes, the linked widget
        # updates automatically — and vice versa.
        # self.z_vars is a 2-D list (list of lists): z_vars[row][col]
        # Each entry is pre-filled with the corresponding DEFAULT_Z value.
        self.z_vars = [[tk.StringVar(value=str(DEFAULT_Z[ri][ci]))
                        for ci in range(len(X_VALS))]
                       for ri in range(len(Y_VALS))]

        # ── Reduce / Restore snapshot ─────────────────────────────────────────
        # When the user clicks "Reduce Data", we save the current grid here
        # so "Restore Data" can put everything back.
        # None means no snapshot has been taken yet.
        self._pre_reduce_snapshot = None

        # ── Horse metadata ────────────────────────────────────────────────────
        self.horse_name_var = tk.StringVar()
        self.meas_date_var  = tk.StringVar(
            value=datetime.date.today().strftime("%d %B %Y"))  # e.g. "16 March 2026"

        # ── Internal state ────────────────────────────────────────────────────
        self._chart_paths    = None    # temp PNG file paths (set after generation)
        self._horse_photo    = None    # PhotoImage for the orientation tab photo
        self._preview_images = []      # keep references so Python doesn't GC them

        # Build all UI components, then centre the window on screen
        self._build_ui()
        self._center_window()
        self._update_stats()

    # =========================================================================
    # TOP-LEVEL UI BUILDERS
    # =========================================================================
    # The UI is assembled from four components stacked vertically:
    #   Header bar  (always visible, shows axis colour key)
    #   Notebook    (the tabbed area — takes up most of the window)
    #   Button bar  (always visible at the bottom, action buttons)
    #   Status bar  (thin bar showing the last action message)
    #
    # Each _build_* method creates its widgets using the parent frame passed in,
    # then packs them into place.  pack() is tkinter's simplest layout manager:
    # widgets stack up (fill="x" means stretch to full width, side="bottom"
    # docks to the bottom of the container).

    def _build_ui(self):
        """Assemble the complete UI by calling each component builder."""
        self._build_header()
        self._build_notebook()
        self._build_button_bar()
        self._build_status_bar()

    def _build_header(self):
        hdr = tk.Frame(self, bg=NAVY_DK); hdr.pack(fill="x")
        left = tk.Frame(hdr, bg=NAVY_DK, pady=12, padx=18); left.pack(side="left")
        tk.Label(left, text="Horse Measure Coordinate System",
                 font=("Helvetica",15,"bold"),
                 fg=WHITE, bg=NAVY_DK).pack(anchor="w")
        tk.Label(left,
                 text="Enter measured Z heights (mm)  \u00b7  interactive 3-D  \u00b7  "
                      "reduce / restore  \u00b7  CSV  \u00b7  PDF report",
                 font=("Helvetica",12),
                 fg=LT_BLUE, bg=NAVY_DK).pack(anchor="w")
        right = tk.Frame(hdr, bg=NAVY_DK, padx=18)
        right.pack(side="right", fill="y", pady=10)
        for label,col in [("X  Lateral",X_AXIS_COL),
                           ("Y  Longitudinal",Y_AXIS_COL),
                           ("Z  Vertical",Z_AXIS_COL)]:
            row = tk.Frame(right, bg=NAVY_DK); row.pack(anchor="e", pady=1)
            tk.Label(row, text="\u2588\u2588\u2588", fg=col, bg=NAVY_DK,
                     font=("Courier",12,"bold")).pack(side="left", padx=(0,6))
            tk.Label(row, text=label, fg=WHITE, bg=NAVY_DK,
                     font=("Helvetica",12)).pack(side="left")

    def _build_notebook(self):
        """
        Create the ttk.Notebook (tabbed panel) and all four tabs.

        ttk.Style lets us apply custom colours to the otherwise plain-looking
        default notebook widget.  style.map() sets different colours for the
        "selected" and "active" (hovered) states of each tab.

        self.nb.select(n) can be called later to switch to tab n programmatically
        — used by the 'Go to Measurement Guide' and 'Go to Data Entry' buttons.
        """
        style = ttk.Style(); style.theme_use("default")
        style.configure("App.TNotebook", background=BG,
                        borderwidth=0, tabmargins=[6,6,0,0])
        style.configure("App.TNotebook.Tab", background=BG_DARK,
                        foreground=DK_GRAY,
                        font=("Helvetica",12,"bold"),
                        padding=[18,8], borderwidth=0)
        # style.map() defines style rules that depend on widget state
        style.map("App.TNotebook.Tab",
                  background=[("selected",NAVY),("active",STEEL)],
                  foreground=[("selected",WHITE),("active",WHITE)])

        self.nb = ttk.Notebook(self, style="App.TNotebook")
        self.nb.pack(fill="both", expand=True)

        t1 = tk.Frame(self.nb, bg=BG)
        self.nb.add(t1, text="   \u2139  Instructions   ")
        self._build_instructions_tab(t1)

        t2 = tk.Frame(self.nb, bg=BG)
        self.nb.add(t2, text="   \U0001f4cd  Measurement Guide   ")
        self._build_measurement_guide_tab(t2)

        t3 = tk.Frame(self.nb, bg=BG)
        self.nb.add(t3, text="   \u270f  Data Entry   ")
        self._build_entry_tab(t3)

        t4 = tk.Frame(self.nb, bg=BG)
        self.nb.add(t4, text="   \U0001f40e  Orientation Guide   ")
        self._build_orientation_tab(t4)

    def _build_button_bar(self):
        """
        Build the persistent action bar fixed to the bottom of the window.

        side="bottom" + pack order: status bar is packed last (innermost bottom),
        so button bar must be packed before it using side="bottom" too —
        tkinter stacks bottom-packed widgets upward from the true bottom.
        The three main action buttons are always visible regardless of which
        tab is active.
        """
        bar = tk.Frame(self, bg=NAVY_DK, pady=10); bar.pack(fill="x", side="bottom")
        make_styled_button(bar, "\u25b6  Preview Charts",
                           TEAL, self._preview_charts,
                           padx=18, pady=9).pack(side="left", padx=12)
        make_styled_button(bar, "\U0001f504  Interactive 3-D",
                           PURPLE, self._open_interactive_3d,
                           padx=18, pady=9).pack(side="left", padx=4)
        make_styled_button(bar, "\u2b07  Save PDF Report",
                           AMBER, self._save_pdf,
                           padx=18, pady=9).pack(side="left", padx=4)
        tk.Label(bar, text="Horse Measure Tool  v5",
                 font=("Helvetica",12), fg="#7788AA",
                 bg=NAVY_DK).pack(side="right", padx=16)

    def _build_status_bar(self):
        """
        Build the thin status bar at the very bottom of the window.

        self.status_var is a StringVar — any method can update the displayed
        message by calling self._set_status("new message").
        The green dot (●) provides a simple visual indicator.
        """
        self.status_var = tk.StringVar(
            value="Ready \u2014 see the Instructions tab if this is your first time.")
        bar = tk.Frame(self, bg=BG_DARK); bar.pack(fill="x", side="bottom")
        tk.Label(bar, text="\u25cf", font=("Helvetica",12),
                 fg=TEAL, bg=BG_DARK, padx=6).pack(side="left")
        tk.Label(bar, textvariable=self.status_var,
                 font=("Helvetica",12), fg=DARK_TEXT,
                 bg=BG_DARK, anchor="w", pady=4).pack(side="left")

    # =========================================================================
    # TAB 1 — INSTRUCTIONS
    # =========================================================================

    def _build_instructions_tab(self, parent):
        sf = ScrollableFrame(parent, bg=BG)
        sf.pack(fill="both", expand=True)
        p = sf.inner

        # Welcome banner
        banner = tk.Frame(p, bg=NAVY_DK); banner.pack(fill="x")
        tk.Label(banner,
                 text="\U0001f40e  Welcome to the Horse Measure Tool  v5",
                 font=("Helvetica",14,"bold"), fg=WHITE, bg=NAVY_DK,
                 pady=14, padx=20).pack(side="left")

        self._instr_section(p, "\U0001f4cb  What Does This Program Do?")
        self._instr_body(p,
            "This tool records the 3-D shape of a horse's back at 42 grid points "
            "(7 columns \u00d7 6 rows), converts those measurements into professional "
            "charts, and exports a PDF report. Version 5 adds comprehensive "
            "educational comments to the source code and promotes the Measurement "
            "Guide to its own dedicated tab.")

        # ── Tabs overview ─────────────────────────────────────────────────────
        self._instr_section(p, "\U0001f5c2  The Four Tabs")
        for bg,title,desc in [
            (NAVY,   "\u2139 Tab 1: Instructions (you are here)",
             "Read this first. Explains every feature in plain language."),
            (TEAL_DK,"\U0001f4cd Tab 2: Measurement Guide",
             "An overhead schematic showing all 42 measurement points on the "
             "horse's back, with X/Y axis arrows, colour-coded point types, and "
             "step-by-step instructions for taking measurements in the field. "
             "Save the diagram as a PNG to print and take to the stable."),
            (STEEL,  "\u270f Tab 3: Data Entry",
             "Enter the horse name, date, and all 42 Z values. "
             "Also contains Reduce Data, Restore Data, Save CSV, Load CSV, "
             "Save Session, Load Session, and Reset buttons."),
            (PURPLE, "\U0001f40e Tab 4: Orientation Guide",
             "A photo of a horse with X, Y, Z axes drawn on it so you always "
             "know which direction each axis points."),
        ]:
            card = tk.Frame(p, bg=bg, padx=14, pady=10)
            card.pack(fill="x", padx=20, pady=4)
            tk.Label(card, text=title, font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=bg).pack(anchor="w")
            tk.Label(card, text=desc, font=("Helvetica",12),
                     fg=WHITE, bg=bg, wraplength=820,
                     justify="left").pack(anchor="w", pady=(4,0))

        # ── Measurement Guide callout ─────────────────────────────────────────
        self._instr_section(p, "\U0001f4cd  Using the Measurement Guide Tab")
        mg_card = tk.Frame(p, bg=WHITE, highlightthickness=2,
                           highlightbackground=TEAL_DK)
        mg_card.pack(fill="x", padx=20, pady=6)
        hbar = tk.Frame(mg_card, bg=TEAL_DK); hbar.pack(fill="x")
        tk.Label(hbar, text="\U0001f4cd  Measurement Guide — New Dedicated Tab",
                 font=("Helvetica",12,"bold"), fg=WHITE, bg=TEAL_DK,
                 padx=10, pady=5).pack(side="left")
        make_styled_button(hbar, "Go to Measurement Guide \u2192",
                           AMBER, lambda: self.nb.select(1),
                           font=("Helvetica",11,"bold"),
                           padx=12, pady=5).pack(side="right", padx=10, pady=4)
        mg_body = (
            "The Measurement Guide tab shows an overhead (bird's-eye) schematic of "
            "the horse's back with all 42 measurement points drawn to scale.\n\n"
            "  \u2022  Gold star = Origin point (X=0, Y=0) — your reference zero\n"
            "  \u2022  Navy dots = Spine points (X=0 column) — along the dorsal midline\n"
            "  \u2022  Teal dots = Withers row (Y=0) — the front reference row\n"
            "  \u2022  Blue dots = Standard grid points\n\n"
            "Hover over any dot to see its (X, Y) coordinates and point number.\n\n"
            "Click '\U0001f5bc Save Diagram as PNG' in that tab to export a print-quality "
            "version you can take to the stable as a measurement reference sheet."
        )
        tk.Label(mg_card, text=mg_body, font=("Helvetica",12),
                 fg=DARK_TEXT, bg=WHITE, wraplength=820,
                 justify="left", padx=12, pady=10).pack(anchor="w")

        # ── Step-by-step ──────────────────────────────────────────────────────
        self._instr_section(p, "\u2705  Step-by-Step Workflow")
        steps = [
            ("Step 1", NAVY,
             "Orient Yourself — Measurement Guide Tab",
             "Click the \U0001f4cd Measurement Guide tab (Tab 2) to see the overhead "
             "schematic of all 42 measurement points. Print it using the 'Save Diagram "
             "as PNG' button and take it to the stable so you know exactly where "
             "to place your measuring instrument on the horse's back."),
            ("Step 2", TEAL_DK,
             "Enter Horse Name and Date",
             "On the \u270f Data Entry tab (Tab 3), fill in the Horse Name and "
             "Measurement Date fields at the top. These appear on the PDF cover page."),
            ("Step 3", STEEL,
             "Enter Z Values",
             "Click any cell in the grid and type the measured Z height in mm. "
             "Cells are pre-filled with formula defaults (+5 mm offset). "
             "Replace them with your real measurements. "
             "Colours update automatically: green = positive, amber = near-zero, "
             "red = strongly negative."),
            ("Step 4", AMBER_DK,
             "Optional: Reduce Data",
             "Click 'Reduce Data' to normalise the surface. The program reads the "
             "Z value at the origin cell (X=0, Y=0), then subtracts that value from "
             "every other cell so the origin becomes zero. Useful for comparing "
             "different horses on the same scale. Use 'Restore Data' to undo this."),
            ("Step 5", PURPLE,
             "Preview Charts",
             "Click the green 'Preview Charts' button (bottom bar) to see all four "
             "static charts. Or click the purple 'Interactive 3-D' button to open a "
             "live rotatable 3-D view of the surface — drag to rotate, scroll to zoom."),
            ("Step 6", "#555550",
             "Save PDF Report",
             "Click the amber 'Save PDF Report' button. Choose a filename and location. "
             "The PDF includes the horse info, data table, and all four charts."),
        ]
        for badge,col,title,desc in steps:
            row_f = tk.Frame(p, bg=BG); row_f.pack(fill="x", padx=20, pady=5)
            badge_f = tk.Frame(row_f, bg=col, width=72)
            badge_f.pack(side="left", fill="y"); badge_f.pack_propagate(False)
            tk.Label(badge_f, text=badge, font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=col, wraplength=65,
                     justify="center").pack(expand=True)
            content = tk.Frame(row_f, bg=WHITE,
                               highlightthickness=1,
                               highlightbackground=MID_GRAY)
            content.pack(side="left", fill="both", expand=True)
            tk.Label(content, text=title, font=("Helvetica",12,"bold"),
                     fg=col, bg=WHITE, anchor="w",
                     padx=12, pady=6).pack(fill="x")
            tk.Frame(content, bg=MID_GRAY, height=1).pack(fill="x")
            tk.Label(content, text=desc, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE, wraplength=780,
                     justify="left", padx=12, pady=8).pack(anchor="w")

        # ── New features in v4 ────────────────────────────────────────────────
        self._instr_section(p, "\U0001f195  New Features in Version 4")

        new_features = [
            (PURPLE, "\U0001f504  Interactive 3-D Chart",
             "The purple 'Interactive 3-D' button in the bottom bar opens a live "
             "matplotlib window showing the 3-D surface. You can:\n"
             "   \u2022  Left-click and drag to rotate the surface to any angle\n"
             "   \u2022  Right-click and drag (or scroll wheel) to zoom in and out\n"
             "   \u2022  Middle-click and drag to pan the view\n"
             "This window stays open while you work. Close it with the X button "
             "when done. The PDF always uses the standard fixed-angle version."),
            (TEAL_DK, "\u2193  Reduce Data",
             "Found on the Data Entry tab side panel. When clicked:\n"
             "   1. The program reads the Z value at the origin cell (X=0, Y=0).\n"
             "   2. That value is subtracted from every cell in the grid.\n"
             "   3. The origin cell becomes 0, and all other cells shift accordingly.\n\n"
             "This is useful for normalising data so you can compare different "
             "horses or sessions on the same relative scale. A snapshot of the "
             "data is saved automatically so you can undo it."),
            (STEEL, "\u2191  Restore Data",
             "Also on the Data Entry side panel. Click this after a Reduce Data "
             "operation to undo it and return all cells to exactly what they were "
             "before the reduction. Only one level of undo is stored — if you "
             "reduce twice without restoring, only the most recent pre-reduce "
             "state can be recovered."),
            (GREEN_OK, "\U0001f4c4  Save CSV",
             "Exports all 42 data points as a comma-separated (.csv) file. "
             "Each row contains three columns: X, Y, Z. This file can be opened "
             "in Excel, Google Sheets, or any data analysis tool. "
             "The CSV also includes a header row."),
            (AMBER_DK, "\U0001f4c2  Load CSV",
             "Imports X, Y, Z data from a CSV file back into the grid. "
             "The CSV must have columns named X, Y, Z (header row required). "
             "Any values whose X or Y coordinates match a grid cell are loaded; "
             "unrecognised coordinates are skipped with a warning."),
        ]
        for col,title,desc in new_features:
            card = tk.Frame(p, bg=WHITE,
                            highlightthickness=2,
                            highlightbackground=col)
            card.pack(fill="x", padx=20, pady=5)
            hbar = tk.Frame(card, bg=col); hbar.pack(fill="x")
            tk.Label(hbar, text=title, font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=col, padx=10, pady=5).pack(side="left")
            tk.Label(card, text=desc, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE, wraplength=820,
                     justify="left", padx=12, pady=8).pack(anchor="w")

        # ── Session / CSV ─────────────────────────────────────────────────────
        self._instr_section(p, "\U0001f4be  Saving and Loading Your Work")
        self._instr_body(p,
            "You have two ways to save data between sessions:")
        self._instr_callout(p, [
            ("\u2913  Save Session / \u2912  Load Session", STEEL,
             "Saves everything (horse name, date, all Z values) to a .json file. "
             "Best for resuming work later in this program."),
            ("\U0001f4c4  Save CSV", GREEN_OK,
             "Saves X, Y, Z data as a .csv file. "
             "Best for sharing with other software (Excel, etc.)."),
            ("\U0001f4c2  Load CSV", AMBER_DK,
             "Loads X, Y, Z data from a .csv file into the grid. "
             "Header row with X, Y, Z column names is required."),
            ("\u21ba  Reset to Defaults", "#666660",
             "Resets all cells to the built-in formula values (+5 mm offset). "
             "Use when starting a brand new measurement session."),
        ])

        # ── Colour coding ─────────────────────────────────────────────────────
        self._instr_section(p, "\U0001f3a8  Cell Colour Coding")
        for bg,fg,border,label,desc in [
            (LT_TEAL, TEAL_DK, TEAL, "Green  (Z > 0 mm)",
             "Back is above the origin level."),
            (LT_AMBER,AMBER_DK,AMBER,"Amber  (-15 to 0 mm)",
             "Back is near the origin level."),
            (LT_CORAL,CORAL,   CORAL,"Red  (Z < -15 mm)",
             "Back curves well below the origin."),
            ("#FFCCCC",CORAL,  CORAL,"Pink  (invalid)",
             "Non-numeric value — correct before generating charts."),
        ]:
            rf = tk.Frame(p, bg=WHITE,
                          highlightthickness=1,
                          highlightbackground=border)
            rf.pack(fill="x", padx=20, pady=3)
            sw = tk.Frame(rf, bg=bg, width=50,
                          highlightthickness=1,
                          highlightbackground=border)
            sw.pack(side="left", fill="y"); sw.pack_propagate(False)
            tk.Label(sw, text="  Z  ", font=("Helvetica",12,"bold"),
                     fg=fg, bg=bg).pack(expand=True)
            tk.Label(rf, text=label, font=("Helvetica",12,"bold"),
                     fg=border, bg=WHITE, width=24,
                     anchor="w", padx=10).pack(side="left")
            tk.Label(rf, text=desc, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE,
                     anchor="w", padx=4, pady=6).pack(side="left")

        # ── Tips ──────────────────────────────────────────────────────────────
        self._instr_section(p, "\U0001f4a1  Tips and Common Mistakes")
        for icon,col,text in [
            ("\u2714", GREEN_OK,
             "Save a session file before closing, even after saving the PDF. "
             "The session file lets you regenerate charts later."),
            ("\u2714", GREEN_OK,
             "Name CSV and session files with the horse name and date for easy retrieval."),
            ("\u26a0", AMBER,
             "Reduce Data subtracts the origin cell from all other cells — not from the "
             "origin cell itself. The origin cell becomes 0 after reduction."),
            ("\u26a0", AMBER,
             "Only type numbers into grid cells. Do not include units like 'mm'."),
            ("\u2718", CORAL,
             "Do not close the program while charts are generating "
             "(cursor shows a spinning wheel). Wait for it to finish."),
        ]:
            rf = tk.Frame(p, bg=WHITE,
                          highlightthickness=1,
                          highlightbackground=MID_GRAY)
            rf.pack(fill="x", padx=20, pady=3)
            tk.Label(rf, text=icon, font=("Helvetica",14,"bold"),
                     fg=col, bg=WHITE, padx=12, pady=6).pack(side="left")
            tk.Label(rf, text=text, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE, wraplength=800,
                     justify="left", padx=6, pady=6).pack(side="left")

        # Ready banner — two buttons: Measurement Guide and Data Entry
        ready = tk.Frame(p, bg=TEAL_DK); ready.pack(fill="x", pady=(14,0))
        tk.Label(ready,
                 text="\u25b6   Ready?  Start with the  \U0001f4cd Measurement Guide  tab, "
                      "then move to  \u270f Data Entry.",
                 font=("Helvetica",13,"bold"), fg=WHITE, bg=TEAL_DK,
                 pady=14, padx=20).pack(side="left")
        make_styled_button(ready, "Measurement Guide \u2192",
                           NAVY, lambda: self.nb.select(1),
                           padx=14, pady=8).pack(side="right", padx=6, pady=8)
        make_styled_button(ready, "Data Entry \u2192",
                           AMBER, lambda: self.nb.select(2),
                           padx=14, pady=8).pack(side="right", padx=6, pady=8)
        tk.Frame(p, bg=BG, height=20).pack()

    # ── Instruction helpers ───────────────────────────────────────────────────

    def _instr_section(self, parent, text):
        frame = tk.Frame(parent, bg=BG); frame.pack(fill="x", padx=20, pady=(16,4))
        tk.Frame(frame, bg=NAVY, width=5).pack(side="left", fill="y")
        tk.Label(frame, text=text, font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG, padx=10, pady=4).pack(side="left")

    def _instr_body(self, parent, text):
        tk.Label(parent, text=text, font=("Helvetica",12),
                 fg=DARK_TEXT, bg=BG, wraplength=860,
                 justify="left", padx=24, pady=3).pack(anchor="w")

    def _instr_callout(self, parent, items):
        row = tk.Frame(parent, bg=BG); row.pack(fill="x", padx=20, pady=6)
        for label,col,desc in items:
            card = tk.Frame(row, bg=WHITE,
                            highlightthickness=2,
                            highlightbackground=col)
            card.pack(side="left", fill="both", expand=True, padx=3)
            tk.Label(card, text=label, font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=col, padx=8, pady=4).pack(fill="x")
            tk.Label(card, text=desc, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE, wraplength=200,
                     justify="left", padx=8, pady=6).pack(anchor="w")

    # =========================================================================
    # TAB 2 — MEASUREMENT GUIDE
    # =========================================================================

    def _build_measurement_guide_tab(self, parent):
        """
        Overhead schematic of the horse's back showing all 42 measurement
        points on a tkinter Canvas.  Fully drawn in code — no image file needed.
        A "Save diagram as PNG" button exports a print-quality version.
        """
        # ── outer layout: canvas left, legend right ───────────────────────────
        left  = tk.Frame(parent, bg=BG, padx=10, pady=10)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(parent, bg=BG_DARK, padx=14, pady=14, width=300)
        right.pack(side="right", fill="y"); right.pack_propagate(False)

        # ── title bar ─────────────────────────────────────────────────────────
        tbar = tk.Frame(left, bg=NAVY_DK); tbar.pack(fill="x")
        tk.Label(tbar,
                 text="\U0001f4cd  Measurement Point Diagram  \u2014  Overhead View",
                 font=("Helvetica",13,"bold"),
                 fg=WHITE, bg=NAVY_DK,
                 pady=8, padx=14).pack(side="left")
        make_styled_button(tbar, "\U0001f5bc  Save Diagram as PNG",
                           TEAL, self._save_diagram_png,
                           font=("Helvetica",11,"bold"),
                           padx=12, pady=6).pack(side="right", padx=10, pady=4)

        # ── the schematic canvas ───────────────────────────────────────────────
        self._diag_canvas = tk.Canvas(left, bg=WHITE,
                                      highlightthickness=1,
                                      highlightbackground=MID_GRAY)
        self._diag_canvas.pack(fill="both", expand=True, pady=(6,0))
        self._diag_canvas.bind("<Configure>", self._draw_measurement_diagram)

        # ── right-panel legend & instructions ─────────────────────────────────
        tk.Label(right, text="HOW TO USE THIS DIAGRAM",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,8))

        steps_text = [
            ("1.", "Stand at the horse's LEFT side, facing the tail."),
            ("2.", "Find the withers — the bony ridge where the neck "
                   "meets the back. The origin row (Y=0) sits "
                   "approximately 50 mm behind the highest point "
                   "of the withers."),
            ("3.", "The dorsal midline (spine) runs down the centre "
                   "of the back — this is the X=0 column."),
            ("4.", "Measure X positions (left–right) across the back "
                   "from the spine: 50, 100, 150 mm to each side."),
            ("5.", "Measure Y positions (front–back) along the spine "
                   "from the origin: 100, 200, 300, 400, 500 mm "
                   "toward the tail."),
            ("6.", "At each of the 42 grid intersections, record the "
                   "height above / below your reference plane — "
                   "this is the Z value you enter in Data Entry."),
        ]
        for num, text in steps_text:
            row = tk.Frame(right, bg=BG_DARK); row.pack(fill="x", pady=3)
            tk.Label(row, text=num, font=("Helvetica",12,"bold"),
                     fg=NAVY, bg=BG_DARK, width=2).pack(side="left", anchor="n",
                                                          pady=2)
            tk.Label(row, text=text, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=BG_DARK,
                     wraplength=235, justify="left").pack(side="left")

        tk.Frame(right, bg=MID_GRAY, height=1).pack(fill="x", pady=10)

        # Point type legend
        tk.Label(right, text="POINT COLOURS",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,6))
        for colour, label in [
            (AMBER,    "\u2605  Origin  (X=0, Y=0)"),
            (NAVY,     "\u25cf  Spine points  (X=0)"),
            (TEAL,     "\u25cf  Withers row  (Y=0)"),
            (STEEL,    "\u25cf  Standard grid points"),
            (X_AXIS_COL, "\u2192  X axis  (left \u2192 right)"),
            (Y_AXIS_COL, "\u2193  Y axis  (withers \u2192 tail)"),
        ]:
            row = tk.Frame(right, bg=BG_DARK, pady=2); row.pack(fill="x")
            tk.Label(row, text="\u2588\u2588", fg=colour, bg=BG_DARK,
                     font=("Courier",12,"bold")).pack(side="left", padx=(0,8))
            tk.Label(row, text=label, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=BG_DARK).pack(side="left")

        tk.Frame(right, bg=MID_GRAY, height=1).pack(fill="x", pady=10)

        tk.Label(right,
                 text="Tip: hover over any dot on the diagram to see "
                      "its X, Y coordinates and point number.",
                 font=("Helvetica",12), fg=DK_GRAY, bg=BG_DARK,
                 wraplength=240, justify="left").pack(anchor="w")

        # Tooltip label at bottom of canvas panel
        self._diag_tooltip_var = tk.StringVar(value="")
        tk.Label(left, textvariable=self._diag_tooltip_var,
                 font=("Helvetica",12), fg=NAVY, bg=BG,
                 anchor="w").pack(fill="x", pady=(4,0))

    def _draw_measurement_diagram(self, event=None):
        """
        Render the overhead schematic onto self._diag_canvas.
        Called on first Configure event and whenever the canvas is resized.
        """
        c = self._diag_canvas
        c.delete("all")

        W = c.winfo_width()
        H = c.winfo_height()
        if W < 50 or H < 50:
            return

        # ── layout geometry ───────────────────────────────────────────────────
        # We map the horse's back (X: -150..+150, Y: 0..-500) into canvas pixels.
        # Add generous margin for labels.
        MARGIN_L = 80   # left margin for Y-axis labels
        MARGIN_R = 30
        MARGIN_T = 60   # top margin for title + X labels
        MARGIN_B = 50   # bottom for "tail" label

        plot_w = W - MARGIN_L - MARGIN_R
        plot_h = H - MARGIN_T - MARGIN_B

        # X range: -150 to +150  →  0 to plot_w
        x_min, x_max = -150, 150
        # Y range: 0 to -500    →  0 to plot_h  (Y=0 at top = withers)
        y_min, y_max = 0, -500

        def px(x): return MARGIN_L + (x - x_min) / (x_max - x_min) * plot_w
        def py(y): return MARGIN_T + (y - y_min) / (y_max - y_min) * plot_h

        # ── background: horse body silhouette (simple oval) ───────────────────
        # Draw a soft rounded rectangle representing the saddle region
        bx0 = px(-160); bx1 = px(160)
        by0 = py(30);   by1 = py(-530)
        c.create_oval(bx0, by0, bx1, by1,
                      fill="#EDE8DF", outline=MID_GRAY,
                      width=2, tags="bg")
        # subtle spine line
        c.create_line(px(0), py(30), px(0), py(-530),
                      fill="#C8C4BB", width=2, dash=(6,4), tags="bg")

        # ── axis arrows ───────────────────────────────────────────────────────
        # X axis arrow (left to right, above the diagram)
        ax_y = MARGIN_T - 28
        c.create_line(px(-150), ax_y, px(150), ax_y,
                      fill=X_AXIS_COL, width=2, arrow=tk.LAST)
        c.create_text(px(0), ax_y - 12,
                      text="X  (left \u2190 spine \u2192 right)",
                      font=("Helvetica",11,"bold"),
                      fill=X_AXIS_COL)

        # Y axis arrow (top to bottom, left of diagram)
        ay_x = MARGIN_L - 48
        c.create_line(ay_x, py(0), ay_x, py(-500),
                      fill=Y_AXIS_COL, width=2, arrow=tk.LAST)
        c.create_text(ay_x, py(-250),
                      text="Y", font=("Helvetica",11,"bold"),
                      fill=Y_AXIS_COL, angle=90)
        c.create_text(ay_x - 2, py(0) - 10,
                      text="withers", font=("Helvetica",10),
                      fill=Y_AXIS_COL, anchor="e")
        c.create_text(ay_x - 2, py(-500) + 10,
                      text="tail", font=("Helvetica",10),
                      fill=Y_AXIS_COL, anchor="e")

        # ── grid lines (faint) ────────────────────────────────────────────────
        for x in X_VALS:
            c.create_line(px(x), py(0), px(x), py(-500),
                          fill="#D8D4CC", width=1, tags="grid")
        for y in Y_VALS:
            c.create_line(px(-150), py(y), px(150), py(y),
                          fill="#D8D4CC", width=1, tags="grid")

        # ── X column labels (top) ─────────────────────────────────────────────
        for x in X_VALS:
            c.create_text(px(x), MARGIN_T - 8,
                          text=f"{x:+d}",
                          font=("Helvetica",10,"bold"),
                          fill=NAVY if x != 0 else AMBER)

        # ── Y row labels (left) ───────────────────────────────────────────────
        for y in Y_VALS:
            c.create_text(MARGIN_L - 8, py(y),
                          text=f"{y:+d}",
                          font=("Helvetica",10,"bold"),
                          fill=NAVY if y != 0 else AMBER,
                          anchor="e")

        # ── measurement points ────────────────────────────────────────────────
        r = max(6, min(11, int(plot_w / 55)))   # dot radius scales with window
        self._diag_point_tags = {}              # tag → (x_val, y_val, pt_num)
        pt_num = 1

        for ri, y in enumerate(Y_VALS):
            for ci, x in enumerate(X_VALS):
                cx, cy = px(x), py(y)
                is_origin = (x == 0 and y == 0)
                is_spine  = (x == 0)
                is_withers= (y == 0)

                if is_origin:
                    fill_col   = AMBER
                    outline_col= AMBER_DK
                    dot_r      = r + 3
                elif is_spine:
                    fill_col   = NAVY
                    outline_col= NAVY_DK
                    dot_r      = r + 1
                elif is_withers:
                    fill_col   = TEAL
                    outline_col= TEAL_DK
                    dot_r      = r + 1
                else:
                    fill_col   = STEEL
                    outline_col= NAVY
                    dot_r      = r

                tag = f"pt_{ri}_{ci}"
                c.create_oval(cx-dot_r, cy-dot_r, cx+dot_r, cy+dot_r,
                              fill=fill_col, outline=outline_col,
                              width=2, tags=(tag, "point"))

                # Point number label (small, inside or below dot)
                c.create_text(cx, cy,
                              text=str(pt_num),
                              font=("Helvetica", 8, "bold"),
                              fill=WHITE if not is_origin else WHITE,
                              tags=(tag, "ptlabel"))

                self._diag_point_tags[tag] = (x, y, pt_num)
                pt_num += 1

        # ── compass / orientation label ───────────────────────────────────────
        c.create_text(W - MARGIN_R - 5, MARGIN_T + 8,
                      text="HEAD", font=("Helvetica",11,"bold"),
                      fill=NAVY, anchor="ne")
        c.create_text(W - MARGIN_R - 5, H - MARGIN_B - 8,
                      text="TAIL", font=("Helvetica",11,"bold"),
                      fill=NAVY, anchor="se")
        c.create_text(MARGIN_L + 5, MARGIN_T + 14,
                      text="LEFT\nflank",
                      font=("Helvetica",9), fill=DK_GRAY, anchor="nw")
        c.create_text(W - MARGIN_R - 5, MARGIN_T + 14,
                      text="RIGHT\nflank",
                      font=("Helvetica",9), fill=DK_GRAY, anchor="ne")

        # ── title ─────────────────────────────────────────────────────────────
        c.create_text(W//2, 14,
                      text="Overhead View  \u2014  42 Measurement Points",
                      font=("Helvetica",12,"bold"),
                      fill=NAVY)

        # ── hover bindings ────────────────────────────────────────────────────
        def on_motion(event):
            hit = c.find_overlapping(event.x-2, event.y-2,
                                     event.x+2, event.y+2)
            msg = ""
            for item in hit:
                tags = c.gettags(item)
                for t in tags:
                    if t in self._diag_point_tags:
                        xv, yv, pn = self._diag_point_tags[t]
                        msg = (f"  Point {pn:02d}   "
                               f"X = {xv:+d} mm   "
                               f"Y = {yv:+d} mm   "
                               f"({'spine' if xv==0 else ('left' if xv<0 else 'right')} / "
                               f"{'withers' if yv==0 else f'{abs(yv)} mm from withers'})")
                        break
                if msg: break
            self._diag_tooltip_var.set(msg)

        c.bind("<Motion>", on_motion)
        c.bind("<Leave>",  lambda e: self._diag_tooltip_var.set(""))

    def _save_diagram_png(self):
        """
        Export the measurement diagram as a high-resolution PNG using
        matplotlib (so it prints cleanly without screen resolution limits).
        """
        horse_name = self.horse_name_var.get().strip()
        safe       = "".join(c for c in horse_name
                             if c.isalnum() or c in " _-").strip()
        default_fn = f"{safe}_measurement_diagram.png" if safe \
                     else "measurement_diagram.png"

        out = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG image","*.png"),("All files","*.*")],
            initialfile=default_fn,
            title="Save Measurement Diagram As")
        if not out: return

        try:
            fig, ax = plt.subplots(figsize=(11, 8))
            fig.patch.set_facecolor(WHITE)
            ax.set_facecolor("#F5F3EE")

            # Body silhouette
            from matplotlib.patches import Ellipse
            ell = Ellipse((0, -250), width=340, height=580,
                          facecolor="#EDE8DF", edgecolor=MID_GRAY,
                          linewidth=1.5, zorder=1)
            ax.add_patch(ell)

            # Spine dashed line
            ax.plot([0,0], [10,-510],
                    color="#C0BBB0", linewidth=1.5,
                    linestyle="--", zorder=2)

            # Grid lines
            for x in X_VALS:
                ax.plot([x,x], [10,-510],
                        color="#DEDAD2", linewidth=0.8, zorder=2)
            for y in Y_VALS:
                ax.plot([-160,160], [y,y],
                        color="#DEDAD2", linewidth=0.8, zorder=2)

            # Plot points
            pt_num = 1
            for ri, y in enumerate(Y_VALS):
                for ci, x in enumerate(X_VALS):
                    is_origin  = (x==0 and y==0)
                    is_spine   = (x==0)
                    is_withers = (y==0)
                    if is_origin:
                        col, sz, zord = AMBER, 220, 6
                    elif is_spine:
                        col, sz, zord = NAVY,  140, 5
                    elif is_withers:
                        col, sz, zord = TEAL,  140, 5
                    else:
                        col, sz, zord = STEEL, 100, 4

                    ax.scatter(x, y, s=sz, c=col, zorder=zord,
                               edgecolors=_darken(col, 0.2), linewidths=1.2)
                    ax.text(x, y, str(pt_num),
                            ha="center", va="center",
                            fontsize=7, fontweight="bold",
                            color=WHITE, zorder=zord+1)
                    pt_num += 1

            # Axis arrows
            ax.annotate("", xy=(165,0), xytext=(-165,0),
                        arrowprops=dict(arrowstyle="-|>",
                                        color=X_AXIS_COL, lw=1.8))
            ax.text(0, 22,
                    "X  —  Lateral  (left \u2190 spine \u2192 right)",
                    ha="center", va="bottom", fontsize=11,
                    fontweight="bold", color=X_AXIS_COL)

            ax.annotate("", xy=(0,-520), xytext=(0,20),
                        arrowprops=dict(arrowstyle="-|>",
                                        color=Y_AXIS_COL, lw=1.8))
            ax.text(-175, -250,
                    "Y  —  Longitudinal\n(withers \u2192 tail)",
                    ha="center", va="center", fontsize=10,
                    fontweight="bold", color=Y_AXIS_COL, rotation=90)

            # Column (X) labels
            for x in X_VALS:
                ax.text(x, 12, f"{x:+d}",
                        ha="center", va="bottom", fontsize=9,
                        fontweight="bold",
                        color=AMBER if x==0 else NAVY)

            # Row (Y) labels
            for y in Y_VALS:
                ax.text(-168, y, f"{y:+d}",
                        ha="right", va="center", fontsize=9,
                        fontweight="bold",
                        color=AMBER if y==0 else NAVY)

            # Orientation labels
            ax.text(0,  16, "WITHERS END", ha="center", va="bottom",
                    fontsize=10, color=NAVY, style="italic")
            ax.text(0, -516, "TAIL END", ha="center", va="top",
                    fontsize=10, color=NAVY, style="italic")
            ax.text(-162, -500, "LEFT\nflank",
                    ha="center", va="bottom", fontsize=9, color=DK_GRAY)
            ax.text( 162, -500, "RIGHT\nflank",
                    ha="center", va="bottom", fontsize=9, color=DK_GRAY)

            # Legend
            from matplotlib.lines import Line2D
            legend_elements = [
                Line2D([0],[0], marker="*", color="w",
                       markerfacecolor=AMBER, markersize=14,
                       label="Origin  (X=0, Y=0)"),
                Line2D([0],[0], marker="o", color="w",
                       markerfacecolor=NAVY, markersize=10,
                       label="Spine points  (X=0)"),
                Line2D([0],[0], marker="o", color="w",
                       markerfacecolor=TEAL, markersize=10,
                       label="Withers row  (Y=0)"),
                Line2D([0],[0], marker="o", color="w",
                       markerfacecolor=STEEL, markersize=10,
                       label="Standard grid points"),
            ]
            ax.legend(handles=legend_elements,
                      loc="lower right", fontsize=10,
                      framealpha=0.9, edgecolor=MID_GRAY)

            hn = self.horse_name_var.get().strip()
            title_str = "Horse Measure  \u2014  42 Measurement Points  (Overhead View)"
            if hn:
                title_str += f"\n{hn}"
            ax.set_title(title_str, fontsize=13,
                         fontweight="bold", color=NAVY, pad=12)

            ax.set_xlim(-185, 185)
            ax.set_ylim(-535, 35)
            ax.set_aspect("equal")
            ax.axis("off")
            fig.tight_layout()

            fig.savefig(out, dpi=200, bbox_inches="tight",
                        facecolor=WHITE)
            plt.close(fig)

            self._set_status(f"Diagram saved: {os.path.basename(out)}")
            messagebox.showinfo("Saved",
                f"Measurement diagram saved to:\n{out}")
            try: os.startfile(out)
            except: pass

        except Exception as ex:
            messagebox.showerror("Diagram Export Error", str(ex))

    # =========================================================================
    # TAB 3 — DATA ENTRY
    # =========================================================================

    def _build_entry_tab(self, parent):
        """
        Build the Data Entry tab — the heart of the application.

        Layout: two columns side by side using pack(side="left" / side="right").
          Left column  — horse info panel, the 6×7 Z grid, live statistics
          Right column — action buttons (reduce, restore, CSV, session, reset)

        pack_propagate(False) on the right panel fixes its width at 260 px
        regardless of its content.
        """
        left  = tk.Frame(parent, bg=BG, padx=14, pady=12)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(parent, bg=BG_DARK, padx=14, pady=12, width=260)
        right.pack(side="right", fill="y"); right.pack_propagate(False)

        self._build_horse_info_panel(left)
        self._build_grid_panel(left)
        self._build_stats_panel(left)
        self._build_side_panel(right)

    def _build_horse_info_panel(self, parent):
        """Build the Horse Name and Measurement Date entry fields."""
        outer = tk.Frame(parent, bg=AMBER_DK); outer.pack(fill="x", pady=(0,8))
        tbar = tk.Frame(outer, bg=AMBER_DK, pady=6, padx=10); tbar.pack(fill="x")
        tk.Label(tbar, text="\U0001f40e  Horse Information",
                 font=("Helvetica",12,"bold"),
                 fg=WHITE, bg=AMBER_DK).pack(side="left")
        tk.Label(tbar, text="Appears on the PDF cover page",
                 font=("Helvetica",12), fg=LT_AMBER,
                 bg=AMBER_DK).pack(side="right")
        inner = tk.Frame(outer, bg=LT_AMBER, padx=12, pady=10)
        inner.pack(fill="x", padx=2, pady=(0,2))

        # Loop builds two rows: one for horse name, one for date.
        # Each tk.Entry is linked to a StringVar (row_var) so the value
        # is always accessible from anywhere in the class via the StringVar.
        for row_var, label, hint in [
            (self.horse_name_var, "Horse Name:",       "e.g.  Thunder"),
            (self.meas_date_var,  "Measurement Date:", "e.g.  15 March 2026"),
        ]:
            row = tk.Frame(inner, bg=LT_AMBER); row.pack(fill="x", pady=3)
            tk.Label(row, text=label, font=("Helvetica",12,"bold"),
                     fg=AMBER_DK, bg=LT_AMBER,
                     width=18, anchor="e").pack(side="left", padx=(0,8))
            tk.Entry(row, textvariable=row_var,
                     font=("Helvetica",12), width=28,
                     relief="flat", bd=0,
                     highlightthickness=2,
                     highlightbackground=AMBER,
                     highlightcolor=AMBER_DK).pack(side="left", ipady=4)
            tk.Label(row, text=hint, font=("Helvetica",12),
                     fg=AMBER, bg=LT_AMBER).pack(side="left", padx=10)

    def _build_grid_panel(self, parent):
        """
        Build the 6×7 data-entry grid.

        Layout engine used here: grid() — more precise than pack() for tables.
        grid(row=r, column=c) places a widget at row r, column c.
        columnspan=n makes a widget span n columns wide.

        Key concepts:
          var.trace_add("write", callback) — fires callback every time the
          StringVar is modified (i.e. every keystroke in the entry field).
          This powers the live colour update and statistics recalculation.

          highlightbackground / highlightcolor — the border colour when the
          entry is unfocused / focused respectively.  Using these with
          relief="flat" and bd=0 gives clean, coloured borders without
          the raised/sunken look of the default Entry style.
        """
        outer = tk.Frame(parent, bg=NAVY); outer.pack(fill="x", pady=(0,8))
        tbar = tk.Frame(outer, bg=NAVY, pady=7, padx=10); tbar.pack(fill="x")
        tk.Label(tbar, text="Z-Height Entry Grid",
                 font=("Helvetica",12,"bold"),
                 fg=WHITE, bg=NAVY).pack(side="left")
        tk.Label(tbar, text="X axis: lateral (mm) \u2190\u2192",
                 font=("Helvetica",12), fg=LT_BLUE, bg=NAVY).pack(side="right")

        inner = tk.Frame(outer, bg=PANEL_BG, padx=10, pady=10)
        inner.pack(fill="x", padx=2, pady=(0,2))

        # Y-axis label on the far left — purely decorative orientation aid
        yl = tk.Frame(inner, bg=PANEL_BG)
        yl.grid(row=0, column=0, rowspan=len(Y_VALS)+2, sticky="ns", padx=(0,4))
        tk.Label(yl, text="Y axis\n\u2191 withers\n|\n|\n\u2193 tail",
                 font=("Helvetica",12), fg=STEEL,
                 bg=PANEL_BG, justify="center").pack(expand=True, fill="y")

        # Header cell: "Y \ X" corner label
        tk.Label(inner, text="Y \\ X",
                 font=("Helvetica",12,"bold"),
                 fg=WHITE, bg=NAVY_DK, width=7,
                 padx=4, pady=5, relief="flat"
                 ).grid(row=0, column=1, padx=2, pady=2)

        # Column header row: X values (-150, -100, ... +150)
        # Gold background for X=0 (spine column); blue for all others
        for ci,xl in enumerate(X_LABELS):
            hbg = AMBER if X_VALS[ci]==0 else STEEL
            tk.Label(inner, text=xl,
                     font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=hbg, width=7,
                     padx=4, pady=5, relief="flat"
                     ).grid(row=0, column=ci+2, padx=2, pady=2)

        # Data rows: one row per Y value, one Entry per X value
        self._entries = []
        for ri,yl_lbl in enumerate(Y_LABELS):
            rbg = AMBER if Y_VALS[ri]==0 else STEEL
            # Row label on the left (the Y value)
            tk.Label(inner, text=yl_lbl,
                     font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=rbg, width=7,
                     padx=4, pady=5, relief="flat"
                     ).grid(row=ri+1, column=1, padx=2, pady=2)
            row_ents = []
            for ci in range(len(X_VALS)):
                var = self.z_vars[ri][ci]
                is_origin = (X_VALS[ci]==0 and Y_VALS[ri]==0)
                is_spine  = (X_VALS[ci]==0)
                e = tk.Entry(inner, textvariable=var,
                             font=("Helvetica",12,"bold"),
                             width=6, justify="center",
                             relief="flat", bd=0,
                             highlightthickness=2,
                             highlightbackground=MID_GRAY,
                             highlightcolor=STEEL)
                e.grid(row=ri+1, column=ci+2, padx=2, pady=2, ipady=5)
                e.configure(bg=cell_bg(var.get()), fg=cell_fg(var.get()))
                # Special border colours for origin and spine cells
                if is_origin:
                    e.configure(highlightbackground=AMBER, highlightcolor=AMBER)
                elif is_spine:
                    e.configure(highlightbackground=NAVY, highlightcolor=NAVY)
                # trace_add: attach a callback that fires on every keystroke.
                # Default arguments (r=ri, c=ci) capture the loop variables —
                # without this, all lambdas would share the final loop values.
                var.trace_add("write",
                    lambda *a, r=ri, c=ci: self._on_cell_change(r,c))
                row_ents.append(e)
            self._entries.append(row_ents)

        # Footer hint row spanning all columns
        tk.Label(inner,
                 text="Gold column = spine (X=0)  |  Gold row = withers (Y=0)  |  "
                      "Gold cell = origin (0,0)  — Reduce Data uses this cell as pivot",
                 font=("Helvetica",12), fg=DK_GRAY, bg=PANEL_BG
                 ).grid(row=len(Y_VALS)+1, column=1,
                        columnspan=len(X_VALS)+1, pady=(6,2), sticky="w")

    def _build_stats_panel(self, parent):
        outer = tk.Frame(parent, bg=NAVY); outer.pack(fill="x", pady=(0,4))
        inner = tk.Frame(outer, bg=LT_BLUE, padx=10, pady=6)
        inner.pack(fill="x", padx=2, pady=(0,2))
        tk.Label(inner, text="Live Statistics:",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=LT_BLUE).grid(row=0, column=0, sticky="w", padx=(0,12))
        self.stat_labels = {}
        for i,(lbl,key) in enumerate([("Min Z","min"),("Max Z","max"),
                                       ("Mean Z","mean"),("Valid cells","count")]):
            tk.Label(inner, text=lbl+":",
                     font=("Helvetica",12), fg=DK_GRAY,
                     bg=LT_BLUE).grid(row=0, column=i*2+1, padx=(10,2))
            sl = tk.Label(inner, text="\u2014",
                          font=("Helvetica",12,"bold"),
                          fg=NAVY, bg=WHITE, width=10,
                          anchor="center", relief="flat", padx=6, pady=2)
            sl.grid(row=0, column=i*2+2, padx=(0,4))
            self.stat_labels[key] = sl

    def _build_side_panel(self, parent):
        # ── Colour legend ─────────────────────────────────────────────────────
        tk.Label(parent, text="CELL COLOURS",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(4,6))
        for bg,fg,border,label in [
            (LT_TEAL, TEAL_DK, TEAL,  "Positive Z  (> 0)"),
            (LT_AMBER,AMBER_DK,AMBER, "Near zero  (\u221215 to 0)"),
            (LT_CORAL,CORAL,   CORAL, "Negative  (< \u221215)"),
            ("#FFCCCC",CORAL,  CORAL, "Invalid value"),
        ]:
            row = tk.Frame(parent, bg=BG_DARK, pady=2); row.pack(fill="x")
            sw = tk.Frame(row, bg=bg, width=34, height=22,
                          highlightthickness=1, highlightbackground=border)
            sw.pack(side="left", padx=(0,8)); sw.pack_propagate(False)
            tk.Label(row, text=label, font=("Helvetica",12),
                     fg=DARK_TEXT, bg=BG_DARK,
                     wraplength=170, justify="left").pack(side="left")

        tk.Frame(parent, bg=MID_GRAY, height=1).pack(fill="x", pady=10)

        # ── Data tools ────────────────────────────────────────────────────────
        tk.Label(parent, text="DATA TOOLS",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,5))

        make_styled_button(parent, "\u2193  Reduce Data",
                           TEAL_DK, self._reduce_data,
                           padx=10, pady=5).pack(fill="x", pady=2)
        make_styled_button(parent, "\u2191  Restore Data",
                           STEEL, self._restore_data,
                           padx=10, pady=5).pack(fill="x", pady=2)

        tk.Frame(parent, bg=MID_GRAY, height=1).pack(fill="x", pady=8)

        # ── CSV ───────────────────────────────────────────────────────────────
        tk.Label(parent, text="CSV IMPORT / EXPORT",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,5))

        make_styled_button(parent, "\U0001f4c4  Save CSV",
                           GREEN_OK, self._save_csv,
                           padx=10, pady=5).pack(fill="x", pady=2)
        make_styled_button(parent, "\U0001f4c2  Load CSV",
                           AMBER_DK, self._load_csv,
                           padx=10, pady=5).pack(fill="x", pady=2)

        tk.Frame(parent, bg=MID_GRAY, height=1).pack(fill="x", pady=8)

        # ── Session ───────────────────────────────────────────────────────────
        tk.Label(parent, text="SESSION",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,5))

        make_styled_button(parent, "\u2913  Save Session",
                           STEEL, self._save_session,
                           padx=10, pady=5).pack(fill="x", pady=2)
        make_styled_button(parent, "\u2912  Load Session",
                           STEEL, self._load_session,
                           padx=10, pady=5).pack(fill="x", pady=2)
        make_styled_button(parent, "\u21ba  Reset to Defaults",
                           "#666660", self._reset,
                           padx=10, pady=5).pack(fill="x", pady=(8,2))

    # =========================================================================
    # TAB 4 — ORIENTATION GUIDE
    # =========================================================================

    def _build_orientation_tab(self, parent):
        left  = tk.Frame(parent, bg=BG, padx=16, pady=14)
        left.pack(side="left", fill="both", expand=True)
        right = tk.Frame(parent, bg=BG_DARK, padx=16, pady=14, width=290)
        right.pack(side="right", fill="y"); right.pack_propagate(False)

        img_path = os.path.join(ASSETS_DIR, "horse_axes.png")
        if PIL_AVAILABLE and os.path.exists(img_path):
            try:
                img = PILImage.open(img_path)
                img.thumbnail((710,430), PILImage.LANCZOS)
                self._horse_photo = ImageTk.PhotoImage(img)
                frm = tk.Frame(left, bg=NAVY_DK,
                               highlightthickness=3,
                               highlightbackground=NAVY)
                frm.pack(anchor="nw")
                tk.Label(frm, image=self._horse_photo,
                         bg=NAVY_DK).pack(padx=3, pady=3)
                tk.Label(left,
                         text="XYZ axes on the horse's back  \u2022  "
                              "Origin (0,0,0) \u2248 50 mm behind withers",
                         font=("Helvetica",12), fg=DK_GRAY,
                         bg=BG, justify="center").pack(pady=(5,0), anchor="w")
            except Exception as e:
                tk.Label(left, text=f"Could not load image: {e}",
                         fg=CORAL, bg=BG,
                         font=("Helvetica",12)).pack()
        elif not PIL_AVAILABLE:
            tk.Label(left,
                     text="Install Pillow:\n\npip install Pillow",
                     font=("Helvetica",12), fg=STEEL, bg=LT_BLUE,
                     padx=30, pady=30, relief="groove").pack(pady=30)
        else:
            tk.Label(left,
                     text="horse_axes.png not found.\n"
                          "Expected at: assets/horse_axes.png",
                     font=("Helvetica",12), fg=CORAL, bg=LT_CORAL,
                     padx=30, pady=30, relief="groove").pack(pady=30)

        tk.Label(right, text="AXIS REFERENCE",
                 font=("Helvetica",12,"bold"),
                 fg=NAVY, bg=BG_DARK).pack(anchor="w", pady=(0,8))
        for colour,title,sub,desc in [
            (X_AXIS_COL,"X  \u2014  Lateral","Left \u2190 to \u2192 Right",
             "-150 mm (left flank) to +150 mm (right flank).\n"
             "Positive X = horse's right side."),
            (Y_AXIS_COL,"Y  \u2014  Longitudinal","Withers \u2190 to \u2192 Tail",
             "0 mm (origin) to -500 mm (loin).\n"
             "Y=0 is the measurement reference."),
            (Z_AXIS_COL,"Z  \u2014  Vertical","\u2193 Down  /  \u2191 Up",
             "Positive = above origin.\nNegative = below.\n"
             "Most contact points will be negative."),
        ]:
            card = tk.Frame(right, bg=WHITE,
                            highlightthickness=2,
                            highlightbackground=colour)
            card.pack(fill="x", pady=4)
            hdr = tk.Frame(card, bg=colour); hdr.pack(fill="x")
            tk.Label(hdr, text=title,
                     font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=colour,
                     padx=8, pady=4).pack(side="left")
            tk.Label(hdr, text=sub,
                     font=("Helvetica",12),
                     fg=WHITE, bg=colour,
                     padx=8, pady=4).pack(side="right")
            tk.Label(card, text=desc,
                     font=("Helvetica",12),
                     fg=DARK_TEXT, bg=WHITE, wraplength=230,
                     justify="left", padx=8, pady=6).pack(anchor="w")

        tk.Frame(right, bg=MID_GRAY, height=1).pack(fill="x", pady=8)
        oc = tk.Frame(right, bg=LT_AMBER,
                      highlightthickness=2,
                      highlightbackground=AMBER)
        oc.pack(fill="x", pady=2)
        tk.Label(oc, text="\u2605  Origin (0, 0, 0)",
                 font=("Helvetica",12,"bold"),
                 fg=AMBER_DK, bg=LT_AMBER,
                 padx=8, pady=4).pack(anchor="w")
        tk.Label(oc,
                 text="~50 mm behind withers, dorsal midline. "
                      "All X, Y, Z values are relative to this point. "
                      "After Reduce Data, this cell's Z becomes 0.",
                 font=("Helvetica",12), fg=DARK_TEXT, bg=LT_AMBER,
                 wraplength=230, justify="left",
                 padx=8, pady=5).pack(anchor="w")

    # =========================================================================
    # CELL / DATA LOGIC
    # =========================================================================

    def _on_cell_change(self, ri, ci):
        """
        Called automatically every time any Z cell is edited (via trace_add).
        Updates the cell's background/foreground colour to reflect the new
        value, then recalculates the live statistics at the bottom of the grid.
        """
        val = self.z_vars[ri][ci].get()
        self._entries[ri][ci].configure(bg=cell_bg(val), fg=cell_fg(val))
        self._update_stats()

    def _update_stats(self):
        """
        Recalculate and display Min, Max, Mean, and valid cell count.
        Only cells with valid numeric values are included.
        Uses a local list 'vals' built with a nested loop and try/except
        so invalid (non-numeric) cells are silently skipped.
        """
        vals = []
        for ri in range(len(Y_VALS)):
            for ci in range(len(X_VALS)):
                try:
                    vals.append(float(self.z_vars[ri][ci].get()))
                except ValueError:
                    pass   # skip non-numeric cells quietly
        if vals:
            self.stat_labels["min"].config(  text=f"{min(vals):.1f} mm")
            self.stat_labels["max"].config(  text=f"{max(vals):.1f} mm")
            self.stat_labels["mean"].config( text=f"{sum(vals)/len(vals):.1f} mm")
            self.stat_labels["count"].config(
                text=f"{len(vals)} / {len(X_VALS)*len(Y_VALS)}")
        else:
            for k in self.stat_labels:
                self.stat_labels[k].config(text="\u2014")

    def _get_z_data(self):
        """
        Read the entire 6×7 grid and return it as a list-of-lists of floats.
        If any cell contains a non-numeric value, it is replaced with the
        formula default and the user is warned about the specific cells.
        """
        result, errors = [], []
        for ri in range(len(Y_VALS)):
            row = []
            for ci in range(len(X_VALS)):
                raw = self.z_vars[ri][ci].get().strip()
                try:
                    row.append(round(float(raw), 4))
                except ValueError:
                    errors.append(
                        f"Y={Y_VALS[ri]:+d}, X={X_VALS[ci]:+d}: '{raw}'")
                    row.append(DEFAULT_Z[ri][ci])   # fall back to formula default
            result.append(row)
        if errors:
            messagebox.showwarning("Invalid cells",
                "Non-numeric values replaced with defaults:\n\n"
                + "\n".join(errors))
        return result

    def _set_grid(self, z_data):
        """
        Write a 6×7 list of values back into the grid StringVars.
        Displays whole numbers without a decimal point (e.g. '5' not '5.0')
        and non-integer values with their natural precision.
        """
        for ri in range(len(Y_VALS)):
            for ci in range(len(X_VALS)):
                val = z_data[ri][ci]
                # isinstance() checks the type at runtime
                if isinstance(val, float) and val == int(val):
                    self.z_vars[ri][ci].set(str(int(val)))
                else:
                    self.z_vars[ri][ci].set(str(val))

    # =========================================================================
    # ACTIONS — data tools
    # =========================================================================

    def _reduce_data(self):
        """
        Subtract the origin cell (X=0, Y=0) value from all other cells.

        Algorithm:
          1. Read the pivot value from z_vars[origin_row][origin_col]
          2. Save the current grid as a snapshot (for Restore Data undo)
          3. Subtract pivot from every cell's value
          4. The origin cell ends up as 0; all others are shifted by -pivot

        Y_VALS.index(0) finds the row index where Y=0 (always row 0 here).
        X_VALS.index(0) finds the column index where X=0 (always column 3).
        Using index() makes the code robust to any reordering of the lists.
        """
        origin_ri = Y_VALS.index(0)
        origin_ci = X_VALS.index(0)
        try:
            pivot = float(self.z_vars[origin_ri][origin_ci].get())
        except ValueError:
            messagebox.showerror("Reduce Data",
                "The origin cell (X=0, Y=0) does not contain a valid number.")
            return

        if pivot == 0.0:
            messagebox.showinfo("Reduce Data",
                "Origin cell is already 0 — no change needed.")
            return

        if not messagebox.askyesno("Reduce Data",
                f"Subtract the origin value ({pivot:+.4g} mm) from all cells?\n\n"
                "The origin cell (X=0, Y=0) will become 0.\n"
                "All other cells will shift by the same amount.\n\n"
                "You can undo this with 'Restore Data'."):
            return

        # Save snapshot BEFORE modifying any values
        self._pre_reduce_snapshot = self._get_z_data()

        for ri in range(len(Y_VALS)):
            for ci in range(len(X_VALS)):
                try:
                    val = float(self.z_vars[ri][ci].get()) - pivot
                    if val == int(val):
                        self.z_vars[ri][ci].set(str(int(val)))
                    else:
                        self.z_vars[ri][ci].set(f"{val:.4g}")
                except ValueError:
                    pass   # skip invalid cells — leave them unchanged

        self._set_status(
            f"Reduce Data applied — pivot was {pivot:+.4g} mm. "
            "Click 'Restore Data' to undo.")

    def _restore_data(self):
        """Undo the last Reduce Data operation."""
        if self._pre_reduce_snapshot is None:
            messagebox.showinfo("Restore Data",
                "No Reduce Data operation has been applied yet.")
            return
        if not messagebox.askyesno("Restore Data",
                "Restore all cells to their values before the last Reduce Data?"):
            return
        self._set_grid(self._pre_reduce_snapshot)
        self._pre_reduce_snapshot = None
        self._set_status("Data restored to pre-Reduce state.")

    def _save_csv(self):
        """Export all X, Y, Z data to a CSV file."""
        horse_name = self.horse_name_var.get().strip()
        safe       = "".join(c for c in horse_name if c.isalnum() or c in " _-").strip()
        default_fn = f"{safe}_horse_measure_data.csv" if safe else "horse_measure_data.csv"

        out = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files","*.csv"),("All files","*.*")],
            initialfile=default_fn,
            title="Save CSV As")
        if not out: return

        Z_DATA = self._get_z_data()
        try:
            with open(out, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["X", "Y", "Z"])
                for ri, y in enumerate(Y_VALS):
                    for ci, x in enumerate(X_VALS):
                        writer.writerow([x, y, Z_DATA[ri][ci]])
            self._set_status(f"CSV saved: {os.path.basename(out)}")
            messagebox.showinfo("CSV Saved",
                f"Saved {len(X_VALS)*len(Y_VALS)} data points to:\n{out}")
        except Exception as ex:
            messagebox.showerror("CSV Error", str(ex))

    def _load_csv(self):
        """Import X, Y, Z data from a CSV file into the grid."""
        path = filedialog.askopenfilename(
            filetypes=[("CSV files","*.csv"),("All files","*.*")],
            title="Load CSV")
        if not path: return

        try:
            loaded, skipped = 0, []
            with open(path, newline="") as f:
                reader = csv.DictReader(f)
                # Accept case-insensitive headers
                for row in reader:
                    row_lower = {k.strip().lower(): v.strip()
                                 for k,v in row.items()}
                    try:
                        x = float(row_lower["x"])
                        y = float(row_lower["y"])
                        z = float(row_lower["z"])
                    except (KeyError, ValueError):
                        skipped.append(str(dict(row)))
                        continue
                    # Find matching grid cell
                    xi = next((i for i,xv in enumerate(X_VALS)
                               if abs(xv - x) < 0.5), None)
                    yi = next((i for i,yv in enumerate(Y_VALS)
                               if abs(yv - y) < 0.5), None)
                    if xi is not None and yi is not None:
                        disp = str(int(z)) if z == int(z) else f"{z:.4g}"
                        self.z_vars[yi][xi].set(disp)
                        loaded += 1
                    else:
                        skipped.append(f"X={x}, Y={y} (no matching grid cell)")

            msg = f"Loaded {loaded} values from:\n{os.path.basename(path)}"
            if skipped:
                msg += f"\n\nSkipped {len(skipped)} rows:\n" + \
                       "\n".join(skipped[:8])
                if len(skipped) > 8:
                    msg += f"\n... and {len(skipped)-8} more"
            self._set_status(f"CSV loaded: {loaded} values from "
                             f"{os.path.basename(path)}")
            messagebox.showinfo("CSV Loaded", msg)
        except Exception as ex:
            messagebox.showerror("CSV Load Error", str(ex))

    # =========================================================================
    # ACTIONS — interactive 3-D
    # =========================================================================

    def _open_interactive_3d(self):
        """
        Open the live rotatable 3-D chart in a background thread.

        ── Why a background thread here? ──
        Chart generation takes a few seconds.  If we ran it on the main thread,
        the GUI would freeze ("hang") until it finished — the window would go
        white and become unresponsive.  By running it on a daemon thread
        (threading.Thread), the main event loop keeps running and the user
        can still interact with the app.

        ── self.after(0, lambda: ...) ──
        tkinter is NOT thread-safe.  Only the main thread may create or modify
        widgets.  self.after(0, fn) schedules fn to run on the main thread
        as soon as the event loop is free — it is the safe way to update the
        GUI from a background thread.

        daemon=True means the thread is automatically killed when the main
        program exits, so it never keeps the process alive unexpectedly.
        """
        Z_DATA = self._get_z_data()
        self._set_status(
            "Opening interactive 3-D window — drag to rotate, scroll to zoom.")
        def run():
            try:
                import matplotlib
                import matplotlib.pyplot as _plt
                _plt.close("all")
                matplotlib.use("TkAgg")
                import importlib; importlib.reload(_plt)

                xa,ya,za,Xg,Yg = make_grid(Z_DATA)
                fig = _plt.figure(figsize=(11,8))
                try:
                    fig.canvas.manager.set_window_title(
                        "Chart A — Interactive 3-D   "
                        "(drag=rotate  scroll=zoom  close when done)")
                except Exception:
                    pass
                ax = fig.add_subplot(111, projection="3d")
                surf = ax.plot_surface(Xg,Yg,za, cmap="RdYlGn_r",
                                       edgecolor="#555", linewidth=0.4,
                                       alpha=0.92, antialiased=True)
                ax.scatter(Xg.ravel(),Yg.ravel(),za.ravel(),
                           color="#111", s=22, zorder=5, label="Grid points")
                ax.scatter([0],[0],[0], color=AMBER, s=200,
                           marker="*", zorder=6, label="Origin (0,0,0)")
                fig.colorbar(surf,ax=ax,shrink=0.5,aspect=12,
                             pad=0.08).set_label("Z height (mm)",fontsize=12)
                ax.set_xlabel("X (mm)  \u2190 left | right \u2192",
                              fontsize=12, labelpad=8)
                ax.set_ylabel("Y (mm)  \u2190 tail | withers \u2192",
                              fontsize=12, labelpad=8)
                ax.set_zlabel("Z (mm)  \u2191 up", fontsize=12, labelpad=8)
                ax.set_xticks(X_VALS)
                ax.set_xticklabels([f"{v:+d}" for v in X_VALS], fontsize=12)
                ax.set_yticks(Y_VALS)
                ax.set_yticklabels([f"{v:+d}" for v in Y_VALS], fontsize=12)
                ax.set_title(
                    "Chart A  \u2014  Interactive 3-D XYZ Surface\n"
                    "Drag to rotate  \u00b7  Scroll to zoom  \u00b7  "
                    "Origin = 50 mm behind withers",
                    fontsize=12, fontweight="bold", color=NAVY, pad=14)
                ax.view_init(elev=28, azim=-50)
                ax.legend(loc="upper right", fontsize=12, framealpha=0.7)
                ax.set_facecolor(BG); fig.patch.set_facecolor(WHITE)
                fig.text(0.5, 0.01,
                         "Left-drag = rotate  |  Right-drag / scroll = zoom  |  "
                         "Middle-drag = pan",
                         ha="center", fontsize=12, color=DK_GRAY)
                _plt.show(block=True)   # block=True keeps the 3-D window alive

            except Exception as ex:
                # self.after() posts the error dialog to the main GUI thread
                self.after(0, lambda: messagebox.showwarning(
                    "Interactive 3-D",
                    f"Could not open interactive window:\n{ex}\n\n"
                    "Use 'Preview Charts' for a static version instead."))
            finally:
                # Always restore the Agg backend when done, even on error
                try:
                    import matplotlib; matplotlib.use("Agg")
                    import importlib, matplotlib.pyplot as _plt2
                    importlib.reload(_plt2)
                except Exception:
                    pass

        threading.Thread(target=run, daemon=True).start()

    # =========================================================================
    # ACTIONS — preview, PDF, session, reset
    # =========================================================================

    def _set_status(self, msg):
        """Update the status bar text immediately (update_idletasks flushes pending GUI events)."""
        self.status_var.set(msg); self.update_idletasks()

    def _preview_charts(self):
        """
        Generate all four charts on a background thread, then display them
        in a scrollable preview window.

        Pattern used throughout chart generation and PDF saving:
          1. Set status + change cursor to "watch" (spinning wheel)
          2. Define a run() function that does the slow work
          3. Start run() on a daemon thread so the GUI stays responsive
          4. Inside run(), use self.after(0, ...) to safely update the GUI
          5. The finally block restores the cursor regardless of success/error
        """
        self._set_status("Generating charts \u2014 please wait...")
        self.config(cursor="watch"); self.update()

        def run():
            try:
                Z_DATA = self._get_z_data()
                paths  = generate_all_charts(Z_DATA)   # creates 4 temp PNG files
                self._chart_paths = paths
                # Schedule the preview window to open on the main thread
                self.after(0, lambda: self._show_preview(paths))
            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("Chart error", str(ex)))
            finally:
                self.after(0, lambda: self.config(cursor=""))
                self.after(0, lambda: self._set_status(
                    "Preview ready \u2014 adjust values or save PDF."))

        threading.Thread(target=run, daemon=True).start()

    def _show_preview(self, paths):
        win = tk.Toplevel(self)
        win.title("Chart Preview \u2014 Horse Measure Surface Analysis")
        win.configure(bg=BG); win.geometry("1040x760")

        hdr = tk.Frame(win, bg=NAVY_DK, pady=8, padx=16); hdr.pack(fill="x")
        tk.Label(hdr, text="Chart Preview",
                 font=("Helvetica",14,"bold"),
                 fg=WHITE, bg=NAVY_DK).pack(side="left")
        name = self.horse_name_var.get().strip()
        if name:
            tk.Label(hdr, text=f"\U0001f40e  {name}",
                     font=("Helvetica",12,"bold"),
                     fg=LT_AMBER, bg=NAVY_DK).pack(side="left", padx=20)
        tk.Label(hdr, text="Scroll to view all four charts",
                 font=("Helvetica",12), fg=LT_BLUE,
                 bg=NAVY_DK).pack(side="left", padx=10)

        outer = tk.Frame(win, bg=BG); outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(canvas, bg=BG)
        cwin  = canvas.create_window((0,0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: (
            canvas.configure(scrollregion=canvas.bbox("all")),
            canvas.itemconfig(cwin, width=e.width)))
        canvas.bind_all("<MouseWheel>",
            lambda e: canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

        chart_meta = [
            ("Chart A","True 3-D XYZ Surface",        NAVY),
            ("Chart B","Topographic Contour Map",      TEAL_DK),
            ("Chart C","Lateral Cross-Section Profiles",STEEL),
            ("Chart D","Spine Profile  (X=0)",         DK_GRAY),
        ]
        self._preview_images = []
        for i,(path,(code,cname,col)) in enumerate(zip(paths, chart_meta)):
            bar = tk.Frame(inner, bg=col)
            bar.pack(fill="x", padx=16, pady=(16 if i==0 else 10, 0))
            tk.Label(bar, text=f"  {code}  \u2014  {cname}  ",
                     font=("Helvetica",12,"bold"),
                     fg=WHITE, bg=col, pady=6).pack(side="left")
            if PIL_AVAILABLE:
                try:
                    img = PILImage.open(path)
                    img.thumbnail((980,560), PILImage.LANCZOS)
                    photo = ImageTk.PhotoImage(img)
                    self._preview_images.append(photo)
                    frm = tk.Frame(inner, bg=WHITE,
                                   highlightthickness=1,
                                   highlightbackground=MID_GRAY)
                    frm.pack(padx=16, pady=(0,4))
                    tk.Label(frm, image=photo, bg=WHITE).pack(padx=2, pady=2)
                except Exception:
                    tk.Label(inner, text=f"Could not load: {path}",
                             fg=CORAL, bg=BG,
                             font=("Helvetica",12)).pack()
            else:
                tk.Label(inner,
                    text="Install Pillow for inline preview:  pip install Pillow\n"
                         f"Chart saved to: {path}",
                    font=("Helvetica",12), fg=STEEL, bg=LT_BLUE,
                    padx=20, pady=20, relief="groove").pack(padx=16, pady=4)

        bot = tk.Frame(win, bg=NAVY_DK, pady=10); bot.pack(fill="x", side="bottom")
        make_styled_button(bot, "\u2b07  Save PDF Report", AMBER,
                           lambda: [win.destroy(), self._save_pdf()],
                           padx=18, pady=8).pack(side="left", padx=12)
        make_styled_button(bot, "\u2715  Close Preview", "#555550",
                           win.destroy,
                           padx=18, pady=8).pack(side="right", padx=12)

    def _save_pdf(self):
        horse_name = self.horse_name_var.get().strip()
        safe       = "".join(c for c in horse_name
                             if c.isalnum() or c in " _-").strip()
        default_fn = f"{safe}_horse_measure_report.pdf" if safe \
                     else "horse_measure_report.pdf"
        out = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF files","*.pdf")],
            initialfile=default_fn,
            title="Save PDF Report As")
        if not out: return

        self._set_status("Generating PDF \u2014 please wait...")
        self.config(cursor="watch"); self.update()
        hn = self.horse_name_var.get().strip()
        md = self.meas_date_var.get().strip()

        def run():
            try:
                Z_DATA = self._get_z_data()
                paths  = generate_all_charts(Z_DATA)
                self._chart_paths = paths
                build_pdf(Z_DATA, paths, out, horse_name=hn, meas_date=md)
                for p in paths:
                    try: os.remove(p)
                    except OSError: pass
                self.after(0, lambda: self._set_status(
                    f"PDF saved: {os.path.basename(out)}"))
                self.after(0, lambda: messagebox.showinfo(
                    "PDF Saved", f"Report saved to:\n{out}"))
                try: os.startfile(out)
                except Exception: pass  # os.startfile not available on all platforms
            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("PDF error", str(ex)))
                self.after(0, lambda: self._set_status("PDF generation failed."))
            finally:
                self.after(0, lambda: self.config(cursor=""))

        threading.Thread(target=run, daemon=True).start()

    def _reset(self):
        if messagebox.askyesno("Reset to defaults",
                "Reset all Z values to formula defaults (+5 mm offset)?"):
            self._set_grid(DEFAULT_Z)
            self._pre_reduce_snapshot = None
            self._set_status("Reset to formula defaults (+5 mm offset).")

    def _save_session(self):
        """
        Save the complete application state to a JSON file.

        JSON (JavaScript Object Notation) is a human-readable text format for
        storing structured data.  Python's json module converts a dict to JSON
        with json.dump() and reads it back with json.load().

        The session file stores:
          horse_name, meas_date — text from the info panel
          x_vals, y_vals        — the axis definitions (for forward compatibility)
          z_data                — the full 6×7 grid as a list of lists
          saved                 — ISO timestamp so you know when it was created

        indent=2 formats the JSON with 2-space indentation for readability.
        datetime.isoformat() returns a standard string like "2026-03-16T14:30:00".
        """
        horse_name = self.horse_name_var.get().strip()
        # Build a safe filename: keep only alphanumeric, space, underscore, hyphen
        safe       = "".join(c for c in horse_name
                             if c.isalnum() or c in " _-").strip()
        default_fn = f"{safe}_horse_measure_session.json" if safe else "horse_measure_session.json"
        out = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON session files","*.json")],
            initialfile=default_fn,
            title="Save Session As")
        if not out: return
        data = {
            "horse_name": self.horse_name_var.get(),
            "meas_date":  self.meas_date_var.get(),
            "x_vals": X_VALS, "y_vals": Y_VALS,
            # Read all 42 StringVars into a 2-D list using a nested comprehension
            "z_data": [[self.z_vars[ri][ci].get()
                        for ci in range(len(X_VALS))]
                       for ri in range(len(Y_VALS))],
            "saved": datetime.datetime.now().isoformat()
        }
        with open(out,"w") as f:
            json.dump(data, f, indent=2)
        self._set_status(f"Session saved: {os.path.basename(out)}")
        messagebox.showinfo("Saved", f"Session saved to:\n{out}")

    def _load_session(self):
        """
        Load application state from a previously saved JSON session file.

        The 'in' keyword checks if a key exists in the dictionary before
        accessing it — this makes loading robust against older session files
        that may be missing newer keys.

        min(len(Y_VALS), len(z_data)) guards against loading a file that was
        saved with a different grid size — it loads as many rows as fit in
        the current grid without going out of bounds.
        """
        path = filedialog.askopenfilename(
            filetypes=[("JSON session files","*.json"),("All files","*.*")],
            title="Load Session")
        if not path: return
        try:
            with open(path) as f:
                data = json.load(f)
            # Restore horse info fields if present in the file
            if "horse_name" in data:
                self.horse_name_var.set(data["horse_name"])
            if "meas_date" in data:
                self.meas_date_var.set(data["meas_date"])
            z_data = data["z_data"]
            for ri in range(min(len(Y_VALS), len(z_data))):
                for ci in range(min(len(X_VALS), len(z_data[ri]))):
                    self.z_vars[ri][ci].set(str(z_data[ri][ci]))
            self._pre_reduce_snapshot = None   # clear any pending undo state
            self._set_status(f"Session loaded: {os.path.basename(path)}")
        except Exception as ex:
            messagebox.showerror("Load error", str(ex))

    # =========================================================================
    # UTILITIES
    # =========================================================================

    def _center_window(self):
        """
        Centre the application window on the screen.

        update_idletasks() forces tkinter to finish calculating widget sizes
        before we read them.  Without this, winfo_reqwidth/height may return 1.

        winfo_reqwidth/height  — the window's requested (natural) size in pixels
        winfo_screenwidth/height — the screen's total resolution in pixels
        geometry("WxH+X+Y") sets window size (W×H) and top-left position (+X+Y).
        Integer division (//) gives whole-pixel coordinates.
        """
        self.update_idletasks()
        w = self.winfo_reqwidth();  h = self.winfo_reqheight()
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")


# =============================================================================
# ENTRY POINT
# =============================================================================
# Python sets __name__ to "__main__" when a file is run directly.
# When the file is imported by another module, __name__ is set to the
# module's name instead — so this block does NOT run on import.
# This is the standard Python pattern for making a file both importable
# and directly executable.
#
# Steps:
#   1. HorseMeasureApp() creates the window and builds all UI components
#   2. app.mainloop() starts the tkinter event loop, which:
#        - Waits for events (mouse clicks, keyboard input, window resize, etc.)
#        - Dispatches each event to the appropriate handler function
#        - Continues until the window is closed (the X button is clicked)

if __name__ == "__main__":
    app = HorseMeasureApp()
    app.mainloop()
