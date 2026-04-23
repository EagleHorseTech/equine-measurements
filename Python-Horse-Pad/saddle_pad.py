"""
saddle_pad.py  v5
=================
Custom Saddle Pad Designer  |  companion to horse_measure.py

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 LEARNING PROJECT — GUIDE FOR HIGH SCHOOL STUDENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
This program takes the 42 XYZ measurements of a horse's back
(collected with horse_measure.py) and computes the exact 3D shape
of a custom saddle pad that perfectly fits that horse.

KEY CONCEPTS you will learn from this code:
  • 3D coordinate geometry  — working with X, Y, Z points in space
  • Surface normals          — vectors perpendicular to a curved surface
  • Numerical differentiation — estimating slopes from data points
  • Interpolation            — smoothly filling gaps between known values
  • GUI programming          — building windows, tabs, buttons with tkinter
  • PDF and CSV export       — saving professional reports and data files
  • Threading                — running slow tasks in the background
  • Object-oriented design   — organising code into classes

HOW THE GEOMETRY WORKS (the core idea):
  Imagine pressing wet clay against a horse's back — it takes the exact
  shape of the back.  That is the pad BOTTOM.  Now peel it off and the
  inside surface is a perfect mirror of the horse.  Next, make the clay
  20 mm thick everywhere (measured at right-angles to the surface, not
  straight up).  The OUTSIDE of the clay is the pad TOP.

  In maths:
  1. Start with 42 XYZ points that describe the horse's back.
  2. At each point, compute the outward unit normal vector N̂
     (a vector pointing straight "away" from the surface).
  3. Move each point 20 mm along its own normal:
         P_top = P_bottom + thickness × N̂
  4. The 42 moved points form the pad top surface.
  5. To fill the data table, cast a vertical ray upward from each
     original (x, y) column and find where it hits the top surface.

INSTALL (run once in your terminal):
    pip install matplotlib numpy scipy reportlab Pillow

FILES NEEDED (in the assets/ subfolder alongside this script):
    assets/horse_axes.png   — coordinate diagram from horse_measure.py
"""

# =============================================================================
# SECTION 1 — IMPORTS
# =============================================================================
# Python's "import" statement loads extra libraries — collections of pre-written
# code that give us powerful tools without writing everything from scratch.
#
# Standard library (built into Python — always available):
#   os        — interact with the file system (paths, checking if files exist)
#   sys       — control the Python interpreter (e.g. exit the program)
#   math      — mathematical functions: sin, cos, sqrt, pi, exp, ...
#   csv       — read and write comma-separated value files (spreadsheets)
#   tempfile  — create temporary files that are cleaned up automatically
#   datetime  — work with dates and times
#   threading — run tasks in the background without freezing the window
#   tkinter   — Python's built-in toolkit for building graphical windows
#   warnings  — control which warning messages Python prints

import os, sys, math, csv, tempfile, datetime
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading

# Third-party libraries (installed separately with pip):
# We use try/except to detect which ones are missing and give a helpful error.
# try: attempt the import
# except ImportError: the library isn't installed — add it to the missing list

missing = []   # keeps track of any libraries that failed to import

try:
    # matplotlib — the main plotting library for creating charts and 3D views
    # numpy      — fast numerical arrays; lets us do maths on whole grids at once
    import matplotlib
    matplotlib.use("Agg")      # "Agg" = non-interactive renderer (saves PNGs)
                               # We switch to "TkAgg" later for rotatable windows
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D          # noqa: F401  (enables 3D)
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection   # filled 3D polygons
    import numpy as np
except ImportError:
    missing.append("matplotlib numpy")

try:
    # scipy — scientific computing; we use it for smooth surface interpolation
    # RectBivariateSpline fits a smooth curve through a grid of data points
    from scipy.interpolate import RectBivariateSpline
    SCIPY_OK = True    # flag: True means scipy is available
except ImportError:
    SCIPY_OK = False   # flag: False means we fall back to simpler interpolation

try:
    # reportlab — professional PDF creation library
    # SimpleDocTemplate  — the overall PDF document
    # Paragraph/Table    — text and table elements
    # PageBreak          — start a new page
    # HRFlowable         — a horizontal rule (line) across the page
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm as RL_MM
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Image as RLImage,
        Table, TableStyle, PageBreak, HRFlowable
    )
except ImportError:
    missing.append("reportlab")

# Pillow (PIL) — image loading for displaying chart previews inside the window.
# Optional: if missing, charts are still saved as files but not shown inline.
PIL_AVAILABLE = False
try:
    from PIL import Image as PILImage, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    pass   # silently skip — we handle PIL_AVAILABLE being False elsewhere

# If any required package is missing, show a clear error message and quit.
# root.withdraw() hides the blank Tk window that would otherwise flash up.
if missing:
    root = tk.Tk(); root.withdraw()
    messagebox.showerror("Missing packages",
        f"Please install:\n  pip install {' '.join(missing)}\n\nThen re-run.")
    sys.exit(1)

# Suppress the tight_layout warning that matplotlib raises with 3D subplots.
# This warning is harmless but clutters the console output.
import warnings
warnings.filterwarnings("ignore",
    message="Tight layout not applied",
    category=UserWarning)

# =============================================================================
# SECTION 2 — CONSTANTS & COLOUR PALETTE  (matches horse_measure.py)
# =============================================================================
# Constants are values that never change while the program runs.
# Defining them once at the top means you only need to change a value
# in ONE place rather than hunting through thousands of lines of code.

# ── Measurement grid ──────────────────────────────────────────────────────────
# The horse's back is measured at a regular grid of 42 points:
#   7 positions across (X axis, side-to-side): -150 to +150 mm from the spine
#   6 positions front-to-back (Y axis): 0 (withers) to -500 mm (towards tail)
#
# These must match horse_measure.py exactly so we can import its CSV files.

X_VALS   = [-150, -100, -50, 0, 50, 100, 150]   # 7 lateral positions (mm)
Y_VALS   = [0, -100, -200, -300, -400, -500]     # 6 longitudinal positions (mm)

# List comprehensions to generate formatted label strings like "+50", "-200"
# f"{x:+d}" formats x as a signed integer: +50, -150, 0 becomes +0
X_LABELS = [f"{x:+d}" for x in X_VALS]
Y_LABELS = [f"{y:+d}" for y in Y_VALS]

# ── Colour palette ────────────────────────────────────────────────────────────
# Colours are stored as hex strings like "#0C447C".
# Hex colour format: #RRGGBB  where each pair is a hexadecimal (base-16) value.
# 00 = none of that colour channel,  FF = maximum.
# Example: #FF0000 = pure red,  #FFFFFF = white,  #000000 = black

NAVY     = "#0C447C";  NAVY_DK  = "#082F57"   # deep blue for headers
STEEL    = "#185FA5";  STEEL_LT = "#2B78C8"   # medium blue for accents
TEAL     = "#0F6E56";  TEAL_DK  = "#0A4F3E"   # green-blue
AMBER    = "#BA7517";  AMBER_DK = "#8F5A10"   # warm gold
CORAL    = "#993C1D";  PURPLE   = "#5B2D8E"   # warning red / interactive
BG       = "#F2F1EC";  BG_DARK  = "#E8E6DF"   # parchment background
LT_BLUE  = "#E6F1FB";  LT_TEAL  = "#E1F5EE"   # light cell backgrounds
LT_CORAL = "#FAECE7";  LT_AMBER = "#FAEEDA"   # light cell backgrounds
MID_GRAY = "#D3D1C7";  DK_GRAY  = "#444441"   # borders and secondary text
WHITE    = "#FFFFFF";  DARK_TEXT= "#2C2C2A"   # pure white / near-black text
GREEN_OK = "#1A7A3A"                           # success green (Compute button)
PAD_COL  = "#8B5E3C";  PAD_COL2 = "#C4884F"   # saddle-leather brown tones

# os.path.abspath(__file__) gives the full path to THIS script file.
# os.path.dirname() strips the filename to get just the folder.
# Result: SCRIPT_DIR is the folder where saddle_pad.py lives.
# ASSETS_DIR is the assets/ subfolder inside that folder — horse_axes.png lives there.
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(SCRIPT_DIR, "assets")

# ── Default pad parameters ────────────────────────────────────────────────────
DEFAULT_THICKNESS_MM     = 20.0   # pad thickness in mm (typical felt pad)
DEFAULT_CORNER_RADIUS_MM = 10.0   # corner rounding radius in mm
DEFAULT_FILLET_MM        =  5.0   # edge taper width in mm

def z_formula(x, y):
    """
    Calculate a plausible default Z height (mm) at grid point (x, y).

    This formula gives a mathematically realistic horse-back shape so the
    program has sensible starting values before real measurements are loaded.

    Parameters
    ----------
    x : int — lateral position in mm (-150 to +150);  0 = spine
    y : int — longitudinal position in mm (0 to -500); 0 = withers

    The formula uses:
      math.sin(math.pi * yn)  — creates the front-to-back dip (the hollow
                                 under the saddle that a rider sits in)
      (x/150)**2              — parabola that makes the surface higher at the
                                 spine and lower at the sides (like a hill)
      math.exp(-yn*3)         — exponential decay that softens the lateral
                                 drop near the withers row
    """
    # Normalise y to the range 0 → 1 so the sine wave fits over the grid.
    # Dividing by -500 also flips the sign because Y values are negative.
    yn = y / -500.0

    return round(
        -18 * math.sin(math.pi * yn)     # front-to-back dip (sine wave)
        + 4 * yn                          # slight tilt toward the tail
        - 30 * (x/150)**2                 # lateral parabola (spine is highest)
        - 5  * (x/150)**2 * math.exp(-yn*3)  # softened lateral drop at withers
    )

# Build the 6×7 grid of default Z values using a NESTED LIST COMPREHENSION.
# Outer loop: each Y position (6 rows)     → for y in Y_VALS
# Inner loop: each X position (7 columns)  → for x in X_VALS
# We add 5 to every value so defaults are slightly above zero (green cells).
DEFAULT_Z = [[z_formula(x, y) + 5 for x in X_VALS] for y in Y_VALS]

# ── Cell colour helpers ───────────────────────────────────────────────────────
# These functions map a Z value to a background/foreground colour so the
# data-entry grid is colour-coded and easy to read at a glance.
#
# Technique: ternary expressions — Python's compact if/else on one line:
#   value_if_true   if   condition   else   value_if_false

def cell_bg(z):
    """Background colour for a horse-back Z cell (green/amber/red scale)."""
    try: z = float(z)          # convert string → number; guard against typos
    except: return "#FFCCCC"   # pink = invalid entry
    return LT_TEAL if z > 0 else (LT_CORAL if z < -15 else LT_AMBER)
    # Green  → Z is positive  (back above origin — high point)
    # Red    → Z is below -15 (significant dip or hollow)
    # Amber  → Z between -15 and 0 (near the reference level)

def cell_fg(z):
    """Foreground (text) colour for a horse-back Z cell."""
    try: z = float(z)
    except: return CORAL
    return TEAL_DK if z > 0 else (CORAL if z < -15 else AMBER_DK)

def pad_cell_bg(z):
    """Background colour for a pad-top Z cell (amber/coral scale)."""
    try: z = float(z)
    except: return "#FFCCCC"
    return LT_AMBER if z >= 0 else LT_CORAL

def pad_cell_fg(z):
    """Foreground colour for a pad-top Z cell."""
    try: z = float(z)
    except: return CORAL
    return AMBER_DK if z >= 0 else CORAL

# ── Button helpers ────────────────────────────────────────────────────────────

def _darken(c, a=0.15):
    """
    Return a slightly darker version of a hex colour string.
    Used to create the "hover" shade when the mouse moves over a button.

    How it works:
      1. Strip the '#' from the hex string
      2. Split into three 2-character pairs: RR GG BB
      3. Convert each from base-16 (hex) to a decimal integer (0-255)
      4. Multiply each channel by (1 - a) to reduce brightness
      5. Convert back to hex and rejoin with '#'

    int(h[i:i+2], 16) reads two hex characters and converts to decimal.
    max(0, ...) prevents a channel from going below 0 (which is invalid).
    """
    h = c.lstrip("#")
    r, g, b = [int(h[i:i+2], 16) for i in (0, 2, 4)]
    return "#{:02x}{:02x}{:02x}".format(
        max(0, int(r*(1-a))),
        max(0, int(g*(1-a))),
        max(0, int(b*(1-a))))

def styled_btn(parent, text, bg, cmd, fg=WHITE,
               font=("Helvetica",12,"bold"), padx=12, pady=6):
    """
    Create and return a flat, colour-coded tkinter Button with hover effects.

    Parameters
    ----------
    parent : tk widget  — the container the button lives inside
    text   : str        — label on the button
    bg     : str        — normal background colour (hex)
    cmd    : callable   — function to run when clicked
    fg     : str        — text colour (default white)
    font   : tuple      — (family, size, weight) font descriptor

    Hover effect technique:
      btn.bind("<Enter>", handler)  — fires when the mouse moves OVER the widget
      btn.bind("<Leave>", handler)  — fires when the mouse moves AWAY
      lambda e: btn.config(bg=hv)  — anonymous one-line function that changes colour
    """
    hv = _darken(bg)   # compute the darker hover shade once
    b = tk.Button(parent, text=text, bg=bg, fg=fg,
                  activebackground=hv, activeforeground=fg,
                  font=font, relief="flat", bd=0,
                  padx=padx, pady=pady, cursor="hand2", command=cmd)
    b.bind("<Enter>", lambda e: b.config(bg=hv))   # mouse enters → darken
    b.bind("<Leave>", lambda e: b.config(bg=bg))   # mouse leaves → restore
    return b

# =============================================================================
# SECTION 3 — GEOMETRY ENGINE
# =============================================================================
# This is the mathematical heart of the program.
#
# WHAT IS A SURFACE NORMAL?
#   At any point on a curved surface (like a horse's back), the "normal"
#   is a vector that points straight "outward" — perpendicular to the surface.
#   Think of it like a pin sticking straight out of the surface at that point.
#
# WHAT IS A UNIT NORMAL?
#   A unit vector has length exactly 1.  We normalise N by dividing by its
#   length so that when we multiply by thickness we travel exactly that many
#   millimetres — no more, no less.
#
# HOW DO WE COMPUTE THE NORMAL FROM DATA?
#   For a surface described by z = f(x, y), the outward normal direction is:
#       N_raw = (-∂z/∂x,  -∂z/∂y,  1)
#   where ∂z/∂x is "how steeply z changes as we move in the x direction".
#   We estimate these slopes using numpy's np.gradient() function, which
#   uses finite differences (comparing neighbouring data points).
#
# FINITE DIFFERENCES (the key numerical idea):
#   If we know z at x=0 and x=50, we can estimate the slope as:
#       ∂z/∂x ≈ (z[x=50] - z[x=0]) / (50 - 0)
#   np.gradient() does this automatically for every point in the grid,
#   using central differences (one point on each side) at interior points
#   and one-sided differences at the boundary edges.

def inflate_saddle_pad(Z_DATA, thickness_mm, corner_radius_mm, fillet_mm):
    """
    Inflate the horse-back surface by thickness_mm along true 3D normals.

    This is the geometric equivalent of pressing a lump of clay against the
    horse's back (bottom surface) and making it uniformly thick (top surface).

    Parameters
    ----------
    Z_DATA          : list[list[float]] — 6×7 measured horse-back Z heights (mm)
    thickness_mm    : float — how thick the pad is (mm), measured along the normal
    corner_radius_mm: float — radius of rounded outer corners (mm)
    fillet_mm       : float — width of the smooth taper zone at the pad edge (mm)

    Returns
    -------
    dict — all computed geometry arrays, explained in inline comments below
    """
    # Convert the Python lists of grid positions into numpy arrays.
    # numpy arrays support fast mathematical operations on all elements at once.
    xa = np.array(X_VALS, float)   # shape (7,)  — the 7 X positions
    ya = np.array(Y_VALS, float)   # shape (6,)  — the 6 Y positions

    # np.meshgrid() turns two 1D arrays into two 2D grids.
    # Xg[ri, ci] = xa[ci]  and  Yg[ri, ci] = ya[ri]
    # Result: every cell (ri, ci) knows BOTH its x and y coordinate.
    # This is essential for vectorised operations over the whole 6×7 grid at once.
    Xg, Yg = np.meshgrid(xa, ya)      # both shape (6, 7)
    Zb      = np.array(Z_DATA, float)  # horse back heights, shape (6, 7)

    # ── Step 1: Compute unit surface normals ──────────────────────────────────
    # np.gradient(Zb, xa, axis=1) computes ∂z/∂x at every grid point.
    # The second argument (xa) provides the actual x-coordinates so the
    # slope is in mm/mm (not per grid-index), giving physically correct normals.
    dZdx = np.gradient(Zb, xa, axis=1)   # slope in the X direction (left-right)
    dZdy = np.gradient(Zb, ya, axis=0)   # slope in the Y direction (front-back)

    # Raw normal vector at each point: N = (-∂z/∂x,  -∂z/∂y,  1)
    # The minus signs are because a surface sloping UP in +X direction
    # has a normal that leans in the -X direction (outward = away from steep side).
    # The Z component is always 1 — normals always point "up" (outward).
    Nx_r = -dZdx          # X component of raw normal
    Ny_r = -dZdy          # Y component of raw normal
    Nz_r = np.ones_like(Zb)  # Z component = 1 everywhere

    # Magnitude (length) of each raw normal vector using Pythagoras in 3D:
    #   |N| = sqrt(Nx² + Ny² + Nz²)
    # On a flat surface (no slope), Nx=Ny=0 so |N|=1 already.
    # On a steep slope, |N| > 1, so we must divide to get a unit vector.
    mag = np.sqrt(Nx_r**2 + Ny_r**2 + Nz_r**2)
    mag[mag < 1e-10] = 1.0  # guard: prevent division by zero at perfectly flat spots

    # Unit normals (length exactly 1 at every point):
    Nx = Nx_r / mag
    Ny = Ny_r / mag
    Nz = Nz_r / mag

    # ── Step 2: Two thickness fields ──────────────────────────────────────────
    # We need TWO different thickness grids for two different purposes:
    #
    # T_grid   — always exactly thickness_mm at all 42 measurement points.
    #            Used for the DATA TABLE so Z_top is always > Z_bottom
    #            (the pad exists at every measured point, no exceptions).
    #
    # T_render — tapered to 0 at the edges and corners.
    #            Used ONLY for the 3D visual charts so the pad looks like
    #            a real physical object with bevelled edges.

    T_grid = np.full_like(Zb, thickness_mm)   # all cells = thickness_mm

    # ── Build the render taper: edge fillet ───────────────────────────────────
    # A "fillet" is a smooth rounded transition — like the curved edge of a
    # thick book cover rather than a sharp right-angle corner.
    #
    # For each grid point, we compute its distance to the nearest boundary
    # of the rectangular measurement region.  Points closer than fillet_mm
    # to the edge get their thickness reduced using a cosine curve.
    #
    # Cosine taper: 0.5 * (1 - cos(π * d/fr))
    #   • When d = 0  (at the boundary): cos(0) = 1   → taper = 0  (no thickness)
    #   • When d = fr (at fillet radius): cos(π) = -1 → taper = 1  (full thickness)
    #   • Smooth S-curve between — no abrupt discontinuities

    T_render = np.full_like(Zb, thickness_mm)

    # Distance from each point to the left/right edges of the grid
    dist_x    = np.minimum(Xg - xa[0],  xa[-1] - Xg)
    # Distance from each point to the front/back edges of the grid
    dist_y    = np.minimum(Yg - ya[-1], ya[0]  - Yg)
    # Distance to the nearest edge (whichever is closer)
    dist_edge = np.clip(np.minimum(dist_x, dist_y), 0.0, None)

    fr = max(fillet_mm, 1.0)   # ensure fillet is at least 1mm to avoid /0
    fillet_mask = np.where(
        dist_edge >= fr,                              # interior: full thickness
        1.0,
        0.5 * (1.0 - np.cos(np.pi * dist_edge / fr)) # edge zone: cosine taper
    )
    T_render = T_render * fillet_mask

    # ── Build the render taper: corner radius ─────────────────────────────────
    # Real saddle pads have rounded corners, not sharp right angles.
    # We apply an additional cosine taper in the four corner zones.
    #
    # For each corner, the "arc centre" is at distance corner_radius_mm
    # from each edge.  Points outside the arc radius get tapered further.
    if corner_radius_mm > 0:
        cr   = corner_radius_mm
        # X-coordinate of the arc centre (same distance from left and right edges)
        cx   = xa[-1] - cr      # = +150 - cr
        # Y-coordinate of the arc centres (top and bottom edges)
        cy_t = ya[0]  - cr      # = 0   - cr  (withers/front edge)
        cy_b = ya[-1] + cr      # = -500 + cr  (tail/back edge)
        ct   = np.ones_like(Xg)  # taper factor: start at 1.0 everywhere

        # sx = +1 checks the right side, sx = -1 checks the left side
        for sx in [+1, -1]:
            for cy_c in [cy_t, cy_b]:
                # Boolean masks selecting the corner zone
                in_x      = sx * Xg > sx * cx           # |X| > cx threshold
                in_y      = (Yg > cy_t) | (Yg < cy_b)  # near top or bottom edge
                in_corner = in_x & in_y                  # in BOTH → inside corner zone

                # Radial distance from the arc centre to this point
                dist_c = np.sqrt((Xg - sx*cx)**2 + (Yg - cy_c)**2)

                # How far PAST the arc radius are we?  Clamped to [0, cr].
                excess = np.clip(dist_c - cr, 0.0, cr)

                # Cosine rolloff: full thickness inside arc, zero at corner tip
                cv = np.where(in_corner,
                              0.5 * (1.0 + np.cos(np.pi * excess / cr)),
                              1.0)  # outside corner zone → no extra taper
                # Take the minimum across all four corners
                ct = np.minimum(ct, cv)
        T_render = T_render * ct

    T = T_render   # short alias used by rendering helper functions

    # ── Step 3: Inflated tip positions ────────────────────────────────────────
    # The pad top is computed by moving each bottom point along its unit normal.
    # This is the core equation:  P_top = P_bottom + thickness * N̂
    #
    # For the VISUAL surface we use T_render (tapered at edges):
    Xp = Xg + T_render * Nx   # x of inflated tip (slightly off the original grid)
    Yp = Yg + T_render * Ny   # y of inflated tip
    Zp = Zb + T_render * Nz   # z of inflated tip

    # For the DATA TABLE we use T_grid (full thickness everywhere) so the
    # table always shows meaningful values at all 42 measurement points.
    Zp_full = Zb + T_grid * Nz   # z component using full thickness

    # ── Step 4: Vertical-ray Z_top at original (x,y) grid ────────────────────
    # The inflated tips (Xp, Yp, Zp) sit slightly OFF the original grid because
    # the normal vectors lean slightly sideways (Nx, Ny ≠ 0).
    #
    # For the data table we need Z_top at the ORIGINAL (x, y) positions —
    # the same X,Y grid as horse_measure.py.  We do this by:
    #   1. Fitting a smooth spline surface through the Zp_full values
    #   2. Evaluating that spline at each original (x, y) column
    #
    # This is equivalent to casting a vertical ray (+Z direction) from each
    # original (x, y) point and finding where it intersects the top surface.
    #
    # ya[::-1] reverses the Y array to ascending order — required by scipy.
    ya_asc = ya[::-1]
    if SCIPY_OK:
        # RectBivariateSpline fits a bicubic spline to the 6×7 Zp_full grid.
        # kx=3, ky=3 means degree-3 (cubic) polynomial in each direction.
        # Cubic splines are smooth, have continuous derivatives, and look natural.
        spl_p = RectBivariateSpline(ya_asc, xa, Zp_full[::-1,:], kx=3, ky=3)
        # Evaluate the spline at every original (y, x) combination.
        # spl_p(y, x) returns a 1×1 array — we extract the scalar with [0,0].
        Z_top = np.array([[float(spl_p(y, x)[0,0])
                           for x in xa] for y in ya])
    else:
        # Fallback (no scipy): use the z component directly (very close to correct)
        Z_top = Zp_full.copy()

    # Build the data table as a list of lists (for display in the GUI grid)
    pad_Z_table = [[round(float(Z_top[ri, ci]), 2)
                    for ci in range(len(X_VALS))]
                   for ri in range(len(Y_VALS))]

    # Return everything the rest of the program needs in a dictionary.
    # A dict maps names (strings) to values — convenient for passing many
    # related items together without a long list of separate variables.
    return {
        "Xg": Xg,  "Yg": Yg,           # original (x,y) meshgrids
        "Z_bottom": Zb,                  # horse back Z — pad bottom surface
        "Xp": Xp,  "Yp": Yp,  "Zp": Zp, # inflated tips (tapered, for charts)
        "Z_top": Z_top,                   # top Z at original (x,y) grid, full thickness
        "T":        T_render,             # tapered thickness field (visual only)
        "T_grid":   T_grid,               # full thickness at all 42 pts (for table)
        "Nx": Nx,  "Ny": Ny,  "Nz": Nz,  # unit normal components at each point
        "pad_Z_table":      pad_Z_table,  # Z_top as a plain list[list] for GUI
        "thickness_mm":     thickness_mm,
        "corner_radius_mm": corner_radius_mm,
        "fillet_mm":        fillet_mm,
    }

# =============================================================================
# SECTION 4 — UPSAMPLER & RENDERING HELPERS
# =============================================================================
# The 6×7 = 42-point measurement grid is too coarse to look smooth on screen.
# We upsample (increase the resolution) to a 150×175 point fine grid before
# plotting so the surfaces look smooth and realistic.
#
# INTERPOLATION — estimating values between known data points:
#   Imagine you know the temperature at noon and midnight.  To estimate the
#   temperature at 3pm, you interpolate — fill in the gap smoothly.
#   Here we do the same in 2D (across the horse's back surface).
#
# BICUBIC SPLINE (scipy) — the best method:
#   Fits a smooth polynomial surface through all 42 known points.
#   "Bicubic" = degree-3 (cubic) polynomial in both X and Y directions.
#   Produces a very smooth, natural-looking surface.
#
# BILINEAR INTERPOLATION (fallback, no scipy needed):
#   Divides the grid into rectangular cells; within each cell, blends
#   linearly between the four corners.  Less smooth but always works.

def _build_regular_fine_grids(geo, factor=25):
    """
    Build smooth high-resolution surfaces on a REGULAR (uniform x,y) grid.
    Uses bicubic spline (scipy) when available, bilinear interpolation otherwise.
    Regular grid avoids mesh-seam artefacts from non-uniform inflated Xp,Yp coords.

    Returns:
        Xu_p, Yu_p   — regular fine grid (Y descending: Y=0 withers at row 0)
        Zbu_p        — bottom surface Z (horse back)
        Zpu_p        — top surface Z (inflated pad top, spline of Zp)
    """
    xa     = np.array(X_VALS, float)
    ya     = np.array(Y_VALS, float)
    ya_asc = ya[::-1]   # ascending: [-500, -400, ..., 0]

    xf = np.linspace(xa[0],  xa[-1], len(xa) * factor)
    yf = np.linspace(ya_asc[0], ya_asc[-1], len(ya) * factor)  # ascending
    Xu, Yu = np.meshgrid(xf, yf)

    def interp_surface(Z):
        """Interpolate coarse 6×7 Z onto the fine grid."""
        Z_asc = Z[::-1, :]   # flip rows so they align with ya_asc
        if SCIPY_OK:
            spl = RectBivariateSpline(ya_asc, xa, Z_asc, kx=3, ky=3)
            return spl.ev(Yu.ravel(), Xu.ravel()).reshape(Yu.shape)
        # Bilinear fallback — no scipy needed
        from numpy import interp as np_interp
        Zfine = np.zeros(Yu.shape)
        for ri_f, yq in enumerate(yf):
            ri_lo = max(0, np.searchsorted(ya_asc, yq) - 1)
            ri_lo = min(ri_lo, len(ya_asc) - 2)
            dy = ya_asc[ri_lo+1] - ya_asc[ri_lo]
            ty = (yq - ya_asc[ri_lo]) / dy if dy != 0 else 0.0
            row = (1 - ty) * Z_asc[ri_lo, :] + ty * Z_asc[ri_lo + 1, :]
            Zfine[ri_f, :] = np_interp(xf, xa, row)
        return Zfine

    Zbu = interp_surface(geo["Z_bottom"])
    Zpu = interp_surface(geo["Zp"])

    # Flip so Y=0 (withers) is at row index 0 — natural for 3D plotting
    return Xu[::-1, :], Yu[::-1, :], Zbu[::-1, :], Zpu[::-1, :]
def _draw_side_walls(ax, geo, facecolor, edgecolor="#1E2E10", alpha=1.0, lw=0.7):
    """
    Draw the four side walls of the pad solid, closing the gap between the
    bottom edge (horse back) and the top edge (inflated pad top).

    Each wall is made of adjacent quadrilateral (4-sided) panels:
      P_bottom[i] → P_bottom[i+1] → P_top[i+1] → P_top[i]
    This gives the pad a solid, physical appearance with visible thickness.

    Parameters
    ----------
    ax        : matplotlib 3D axes to draw on
    geo       : geometry dict from inflate_saddle_pad()
    facecolor : colour of the wall surface
    edgecolor : colour of the thin lines between panels
    alpha     : opacity (0 = invisible, 1 = fully opaque)
    lw        : line width of panel edges
    """
    # Extract the coarse 6×7 grid edge positions from the geometry dict
    Xg, Yg, Zb = geo["Xg"], geo["Yg"], geo["Z_bottom"]   # bottom edge
    Xp, Yp, Zp = geo["Xp"], geo["Yp"], geo["Zp"]          # top edge (true inflated)

    def quads(xb, yb, zb, xt, yt, zt):
        """
        Build a list of quad panels along one edge of the pad.
        Each panel connects two adjacent bottom points to two adjacent top points,
        forming a quadrilateral face of the pad side wall.
        """
        return [
            [(xb[i],   yb[i],   zb[i]),    # bottom-left corner
             (xb[i+1], yb[i+1], zb[i+1]), # bottom-right corner
             (xt[i+1], yt[i+1], zt[i+1]), # top-right corner
             (xt[i],   yt[i],   zt[i])]    # top-left corner
            for i in range(len(xb) - 1)   # one quad per pair of adjacent points
        ]

    polys = []
    # Front edge (Y = Y_VALS[0] = 0, the withers row, first row of grid)
    polys += quads(Xg[0,:],  Yg[0,:],  Zb[0,:],  Xp[0,:],  Yp[0,:],  Zp[0,:])
    # Back edge (Y = Y_VALS[-1] = -500, tail row, last row of grid)
    polys += quads(Xg[-1,:], Yg[-1,:], Zb[-1,:], Xp[-1,:], Yp[-1,:], Zp[-1,:])
    # Left edge (X = X_VALS[0] = -150, first column of grid)
    polys += quads(Xg[:,0],  Yg[:,0],  Zb[:,0],  Xp[:,0],  Yp[:,0],  Zp[:,0])
    # Right edge (X = X_VALS[-1] = +150, last column of grid)
    polys += quads(Xg[:,-1], Yg[:,-1], Zb[:,-1], Xp[:,-1], Yp[:,-1], Zp[:,-1])

    # Poly3DCollection renders a list of 3D polygons as filled surfaces.
    # add_collection3d() adds them to the 3D axes.
    ax.add_collection3d(Poly3DCollection(
        polys, facecolor=facecolor, edgecolor=edgecolor,
        alpha=alpha, linewidth=lw))


def _draw_normal_vectors(ax, geo, color="#FF5500", dot_color="#CC2200",
                          lw=1.8, dot_size=28, alpha=0.90):
    """
    Draw all 42 surface normal vectors as orange "quill" lines on the 3D plot.

    Each vector is drawn as a line from the horse-back point (bottom of pad)
    to the inflated tip (top of pad).  The length of each line equals the
    local pad thickness.  A dot is placed at each end for clarity.

    Visualising the normals helps you see:
      • How the normals fan outward on sloped sections (sides of the back)
      • How they point nearly straight up at the flat spine
      • Why Z_offset < thickness at the sides (normals lean away from vertical)

    Parameters
    ----------
    ax        : matplotlib 3D axes
    geo       : geometry dict from inflate_saddle_pad()
    color     : colour of the normal vector lines and tip dots (orange)
    dot_color : colour of the base dots at the horse-back points (red)
    lw        : line width of the vector lines
    dot_size  : size of the scatter dots (in points²)
    alpha     : opacity of the lines (0 = invisible, 1 = fully opaque)

    zorder controls which objects appear "on top" when they overlap.
    Higher zorder = drawn last = appears in front.  We use 20/21 to ensure
    the vectors appear in front of the surfaces (which use default zorder).
    """
    Xg, Yg, Zb = geo["Xg"], geo["Yg"], geo["Z_bottom"]  # bottom (horse back)
    Xp, Yp, Zp = geo["Xp"], geo["Yp"], geo["Zp"]         # top (inflated tip)

    # Iterate over all 42 grid points using nested loops:
    # ri = row index (0-5 for Y values)
    # ci = column index (0-6 for X values)
    for ri in range(len(Y_VALS)):
        for ci in range(len(X_VALS)):
            # Draw a line from the bottom point to the top point.
            # ax.plot() with two-element lists draws a single line segment.
            ax.plot([Xg[ri,ci], Xp[ri,ci]],   # x: start → end
                    [Yg[ri,ci], Yp[ri,ci]],   # y: start → end
                    [Zb[ri,ci], Zp[ri,ci]],   # z: start → end
                    color=color, lw=lw, alpha=alpha, zorder=20)
            # Orange dot at the tip (top of pad)
            ax.scatter([Xp[ri,ci]], [Yp[ri,ci]], [Zp[ri,ci]],
                       color=color, s=dot_size, zorder=21)
            # Red dot at the base (horse's back)
            ax.scatter([Xg[ri,ci]], [Yg[ri,ci]], [Zb[ri,ci]],
                       color=dot_color, s=18, zorder=21)


def _set_tight_z(ax, Zbu, Zpu, pad_frac=0.15):
    """
    Set the Z-axis limits tightly around the pad surfaces.

    Without this, matplotlib auto-scales the Z axis to the full range of
    all 3D data, which can make the pad's ~20mm thickness look like a flat
    sliver.  By clamping Z to just above and below the pad surfaces, the
    thickness becomes clearly visible.

    Parameters
    ----------
    ax       : matplotlib 3D axes
    Zbu      : 2D array of bottom surface Z values (fine grid)
    Zpu      : 2D array of top surface Z values (fine grid)
    pad_frac : fraction of total span to add as margin above/below
    """
    span   = float(Zpu.max()) - float(Zbu.min())   # total height of the pad + back
    margin = max(span * pad_frac, 6.0)              # at least 6mm breathing room
    ax.set_zlim(float(Zbu.min()) - margin,
                float(Zpu.max()) + margin)


def _apply_axes(ax, geo, horse_name, subtitle, elev, azim, bg="#EAE8E0"):
    """
    Apply consistent axis labels, tick marks, title and viewing angle to a
    3D matplotlib axes object.  Called by every chart function to ensure
    all 3D plots have the same professional look.

    elev = elevation angle in degrees (how high above the "ground" we look)
    azim = azimuth angle in degrees  (rotation around the vertical axis)
    view_init(elev=28, azim=-45) sets the initial camera position.
    """
    ax.set_xlabel("X (mm)  ← left | right →",  fontsize=10, labelpad=7)
    ax.set_ylabel("Y (mm)  ← tail | withers →", fontsize=10, labelpad=7)
    ax.set_zlabel("Z (mm)",                      fontsize=10, labelpad=5)
    # Set tick positions and format them as signed integers (+50, -150, etc.)
    ax.set_xticks(X_VALS); ax.set_xticklabels([f"{v:+d}" for v in X_VALS], fontsize=8)
    ax.set_yticks(Y_VALS); ax.set_yticklabels([f"{v:+d}" for v in Y_VALS], fontsize=8)
    # Add horse name to title if provided (empty string → no suffix)
    hn = f" — {horse_name}" if horse_name.strip() else ""
    ax.set_title(f"Saddle Pad{hn}\n{subtitle}",
                 fontsize=11, fontweight="bold", color=NAVY, pad=12)
    ax.view_init(elev=elev, azim=azim)  # set camera angle
    ax.set_facecolor(bg)                 # set the axes background colour


def _save_fig(fig, dpi=130):
    """
    Save a matplotlib Figure to a temporary PNG file and return its path.

    tempfile.NamedTemporaryFile() creates a uniquely-named file in the
    system's temp directory.  delete=False means the file is NOT auto-deleted
    when closed — we need it to persist until the PDF is built.

    dpi = dots per inch — controls image quality/size.  130 dpi gives a
    good balance between sharpness and file size for PDF embedding.

    bbox_inches="tight" crops any extra white space from the edges.

    plt.close(fig) releases the memory used by the figure — important when
    generating many charts in sequence to avoid memory buildup.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp.close()   # close the file handle (the file still exists on disk)
    fig.savefig(tmp.name, dpi=dpi, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close(fig)   # free memory
    return tmp.name  # caller will embed this PNG in the PDF or display it


# =============================================================================
# SECTION 5 — CHART FUNCTIONS
# =============================================================================
# Each function creates one chart (PNG image file) using matplotlib.
#
# matplotlib's 3D plotting system:
#   fig = plt.figure()                    — create a figure (blank canvas)
#   ax  = fig.add_subplot(111, projection="3d")  — add a 3D plotting area
#   ax.plot_surface(X, Y, Z, cmap=...)   — draw a coloured 3D surface
#   ax.add_collection3d(Poly3DCollection(...)) — add filled 3D polygons
#
# Colour maps (cmap):
#   A colour map smoothly maps data values to colours.
#   "RdYlGn_r" = Red→Yellow→Green reversed (green=high, red=low).
#   LinearSegmentedColormap.from_list() creates a custom colour map
#   from a list of colours — here we use felt greens and browns.

def chart_analytical_3d(geo, horse_name="", elev=28, azim=-45):
    """
    Chart 1 — Analytical 3D view.

    Shows three things at once:
      • The horse's back as a colour-coded heatmap (green=high, red=low)
      • The inflated pad top as a solid grey-green felt surface
      • All 42 normal vectors as orange lines (each line = the pad thickness)

    This chart is saved as a static PNG for the PDF report.
    Use the 🐴 Interactive 3-D button to get a rotatable live window.
    """
    from matplotlib.colors import LinearSegmentedColormap

    # Get the high-resolution (150×175 point) regular grid for smooth surfaces
    Xu_p, Yu_p, Zbu_p, Zpu_p = _build_regular_fine_grids(geo)

    # figsize=(12, 8) sets the figure width and height in inches
    fig = plt.figure(figsize=(12, 8))
    # projection="3d" creates a 3D axes — needed for plot_surface
    ax  = fig.add_subplot(111, projection="3d")
    fig.patch.set_facecolor(WHITE)   # white background for the whole figure

    # Custom colour map for the felt top: light sage green gradient
    felt_top = LinearSegmentedColormap.from_list("ft",["#A8B498","#C4D4B0","#DCE8CC"])
    felt_bot_cm = "RdYlGn_r"   # built-in: Red→Yellow→Green reversed

    # Draw the bottom (horse back) as a heatmap surface.
    # alpha=0.88 makes it slightly transparent so both surfaces are visible.
    # shade=True adds lighting simulation — makes the surface look 3D.
    # edgecolor='none' hides the mesh grid lines between faces.
    # sb = the returned surface object, needed for the colour bar below.
    sb = ax.plot_surface(Xu_p, Yu_p, Zbu_p, cmap=felt_bot_cm,
                         alpha=0.88, edgecolor='none', antialiased=True, shade=True)

    # Draw the top (pad surface) fully opaque (alpha=1.00) so it looks solid
    ax.plot_surface(Xu_p, Yu_p, Zpu_p, cmap=felt_top,
                    alpha=1.00, edgecolor='none', antialiased=True, shade=True)

    # Close the pad with side walls (the ~20mm thick edges)
    _draw_side_walls(ax, geo, facecolor="#9AAA88", edgecolor="#1E2E10")

    # Draw the dark edge binding along the four perimeter edges of the top surface.
    # Xu_p[0,:] = first row (Y=0, withers edge), Xu_p[-1,:] = last row (tail edge)
    # Xu_p[:,0] = first column (left edge), Xu_p[:,-1] = last column (right edge)
    ec = "#1A2810"   # very dark green
    for xr, yr, zr in [(Xu_p[0,:],  Yu_p[0,:],  Zpu_p[0,:]),
                        (Xu_p[-1,:], Yu_p[-1,:], Zpu_p[-1,:]),
                        (Xu_p[:,0],  Yu_p[:,0],  Zpu_p[:,0]),
                        (Xu_p[:,-1], Yu_p[:,-1], Zpu_p[:,-1])]:
        ax.plot(xr, yr, zr, color=ec, lw=2.5, zorder=10)

    # Overlay all 42 normal vectors as orange quill lines
    _draw_normal_vectors(ax, geo)

    # Clamp Z axis to pad height so 20mm thickness is clearly visible
    _set_tight_z(ax, Zbu_p, Zpu_p)

    # Add a colour bar key for the bottom heatmap
    # shrink, aspect, pad control the size and position of the colour bar
    fig.colorbar(sb, ax=ax, shrink=0.32, aspect=10, pad=0.08,
                 label="Horse-back Z — mating surface (mm)")

    # Apply standardised labels, title, and camera angle
    _apply_axes(ax, geo, horse_name,
        f"Solid surface + all 42 normal vectors (orange)\n"
        f"Thickness {geo['thickness_mm']:.0f} mm  ·  "
        f"Corner R {geo['corner_radius_mm']:.0f} mm  ·  "
        f"Fillet {geo['fillet_mm']:.0f} mm",
        elev, azim)
    fig.text(0.5, 0.01,
             "Static chart for PDF/preview — use  🐴 Interactive 3-D  for a rotatable view",
             ha="center", fontsize=10, color=DK_GRAY)
    return _save_fig(fig)   # save to temp PNG and return file path


def chart_realistic_3d(geo, horse_name="", elev=28, azim=-45):
    """
    Chart 2 — Realistic grey-green felt render, side-by-side two views.

    Left panel  (elev=28, azim=-45): standard front-left view.
    Right panel (elev=22, azim=+15): end-on view from the withers side,
      which makes the front-to-back "rocker" curve clearly visible —
      the pad is higher at the withers, dips in the middle, and rises
      again at the loin, allowing the horse to move freely.

    No normal vectors in this chart — the goal is a realistic appearance.
    """
    from matplotlib.colors import LinearSegmentedColormap

    # Build the smooth fine-grid surfaces once and reuse for both panels
    Xu_p, Yu_p, Zbu_p, Zpu_p = _build_regular_fine_grids(geo)

    # fig.add_subplot(121) → 1 row, 2 columns, panel 1
    # fig.add_subplot(122) → 1 row, 2 columns, panel 2
    fig = plt.figure(figsize=(14, 7))
    fig.patch.set_facecolor("#F5F3EE")

    # Two custom colour maps for the felt material:
    felt_top = LinearSegmentedColormap.from_list("ft",["#A8B498","#C0CEB0","#D4E0C8"])
    felt_bot = LinearSegmentedColormap.from_list("fb",["#505840","#6A7258","#808A70"])

    def draw(ax, elev, azim, ttl):
        """Draw one complete pad view into the given axes object."""
        # Dark bottom (slightly transparent) — the horse-back mating surface
        ax.plot_surface(Xu_p, Yu_p, Zbu_p, cmap=felt_bot,
                        alpha=0.88, edgecolor='none', antialiased=True, shade=True)
        # Bright top — the pad's outer felt surface
        ax.plot_surface(Xu_p, Yu_p, Zpu_p, cmap=felt_top,
                        alpha=1.00, edgecolor='none', antialiased=True, shade=True)
        # Felt side walls
        _draw_side_walls(ax, geo, "#9AAA80", edgecolor="#1E2E10")
        # Dark stitched-binding edge on top perimeter
        ec = "#1A2810"
        for xr,yr,zr in [(Xu_p[0,:],  Yu_p[0,:],  Zpu_p[0,:]),
                          (Xu_p[-1,:], Yu_p[-1,:], Zpu_p[-1,:]),
                          (Xu_p[:,0],  Yu_p[:,0],  Zpu_p[:,0]),
                          (Xu_p[:,-1], Yu_p[:,-1], Zpu_p[:,-1])]:
            ax.plot(xr, yr, zr, color=ec, lw=2.5, zorder=10)
        _set_tight_z(ax, Zbu_p, Zpu_p)
        _apply_axes(ax, geo, horse_name, ttl, elev, azim)

    # Left panel — standard three-quarter view
    ax1 = fig.add_subplot(121, projection="3d")
    draw(ax1, 28, -45, f"Standard view\nGrey-green felt  ·  {geo['thickness_mm']:.0f} mm thick")

    # Right panel — looking along the Y axis from the withers end
    ax2 = fig.add_subplot(122, projection="3d")
    draw(ax2, 22, 15,
         f"Withers-end view\nFront-to-back rocker clearly visible")

    fig.suptitle(f"Saddle Pad — Realistic Felt Render  ·  "
                 f"Left: standard view  ·  Right: withers-end (rocker visible)",
                 fontsize=12, fontweight="bold", color=NAVY, y=0.98)
    fig.text(0.5, 0.01,
             "Static chart for PDF/preview — use  🐴 Interactive 3-D  for rotatable views",
             ha="center", fontsize=10, color=DK_GRAY)
    # subplots_adjust sets the margins manually — more reliable than tight_layout
    # when 3D axes are involved (tight_layout triggers a known matplotlib warning)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.04,
                        wspace=0.10)
    return _save_fig(fig)


def chart_cross_sections(geo, horse_name=""):
    """
    Chart 3 — Six lateral cross-section profiles, one per Y row.

    For each Y position (front-to-back), this chart shows:
      • Dashed line = horse's back Z values (pad bottom)
      • Solid line  = pad top Z values at the same X positions
      • Shaded band = the pad material between them

    This is like slicing the pad with 6 vertical planes and looking at
    the cut edge — you can see the arch (spine is highest, sides drop away)
    and how the pad thickness follows the curved surface uniformly.
    """
    Zb = geo["Z_bottom"]   # horse back Z values (6×7 array)
    Zt = geo["Z_top"]      # pad top Z values (6×7 array, same X,Y grid)

    fig, ax = plt.subplots(figsize=(11, 6))
    fig.patch.set_facecolor(WHITE)
    ax.set_facecolor(BG)

    # Generate 6 evenly-spaced colours from the "viridis" colour map.
    # np.linspace(0.1, 0.9, 6) = [0.1, 0.26, 0.42, 0.58, 0.74, 0.9]
    # — spread across the map, avoiding the very dark and very light extremes.
    clrs = plt.cm.viridis(np.linspace(0.1, 0.9, len(Y_VALS)))

    # enumerate() gives both the index (ri) and value (yv) at each iteration
    for ri, yv in enumerate(Y_VALS):
        c = clrs[ri]   # unique colour for this Y row
        # Shade the region between the bottom and top curves
        ax.fill_between(X_VALS, Zb[ri,:], Zt[ri,:], alpha=0.22, color=c)
        # Horse back (dashed, slightly faded)
        ax.plot(X_VALS, Zb[ri,:], ls="--", lw=1.5, color=c, alpha=0.65)
        # Pad top (solid, with a dot at each of the 7 measurement points)
        ax.plot(X_VALS, Zt[ri,:], ls="-", lw=2.2, color=c,
                marker="o", ms=5, label=f"Y={yv:+d}")

    # Horizontal dotted reference line at Z=0 (the coordinate origin)
    ax.axhline(0, color="#888", lw=0.8, ls=":", alpha=0.5)
    ax.set_xlabel("X (mm)   ← left  |  right →", fontsize=12)
    ax.set_ylabel("Z (mm)", fontsize=12)
    ax.set_xticks(X_VALS)   # tick marks exactly at our 7 measurement positions
    hn = f" — {horse_name}" if horse_name.strip() else ""
    ax.set_title(f"Cross-Section Profiles{hn}\n"
                 "Solid = pad top  ·  Dashed = horse back  ·  Shaded = pad material",
                 fontsize=11, fontweight="bold", color=NAVY)
    ax.legend(fontsize=9, loc="upper right", ncol=3, framealpha=0.8)
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    return _save_fig(fig)


def chart_top_contour(geo, horse_name=""):
    """
    Chart 4 — Bird's-eye (top-down) contour map of the pad top surface.

    A contour map uses lines of equal height, like the rings on a topographic
    map.  Here darker brown = lower Z (sides), lighter cream = higher Z (spine).
    The 42 measurement point locations are shown as navy dots.
    """
    from matplotlib.colors import LinearSegmentedColormap

    xa     = np.array(X_VALS, float)
    # Y_VALS[::-1] reverses [0,-100,...,-500] to ascending [-500,...,0]
    # scipy's spline fitter requires ascending coordinate arrays
    ya_asc = np.array(Y_VALS[::-1], float)
    Zt = geo["Z_top"]   # 6×7 pad top Z values
    Xg = geo["Xg"]      # original X meshgrid (for the measurement dot overlay)
    Yg = geo["Yg"]

    # Build a dense 200×200 grid for smooth contours
    xf = np.linspace(xa[0], xa[-1], 200)
    yf = np.linspace(ya_asc[0], ya_asc[-1], 200)
    Xu, Yu = np.meshgrid(xf, yf)

    # Fit a bicubic spline to the 6×7 data and evaluate at 200×200.
    # Zt[::-1,:] flips rows so they align with ascending ya_asc.
    # .ev() evaluates spline at scattered points; .ravel()/.reshape() handle shape.
    spl = RectBivariateSpline(ya_asc, xa, Zt[::-1,:], kx=3, ky=3)
    Ztu = spl.ev(Yu.ravel(), Xu.ravel()).reshape(Yu.shape)

    fig, ax = plt.subplots(figsize=(8, 7))
    fig.patch.set_facecolor(WHITE)
    ax.set_facecolor(BG)

    # Custom warm colour map: dark saddle-brown (low) → tan → cream (high)
    warm = LinearSegmentedColormap.from_list("w", ["#5A3010","#C4884F","#F5E8D0"])

    # contourf = filled contours (coloured bands between levels)
    # Yu[::-1,:] and Ztu[::-1,:] flip Y back to descending (Y=0 at top)
    cf = ax.contourf(Xu, Yu[::-1,:], Ztu[::-1,:], levels=14, cmap=warm)
    # contour = outlines only (thin black lines on top of the fills)
    ax.contour( Xu, Yu[::-1,:], Ztu[::-1,:], levels=14,
                colors="k", linewidths=0.25, alpha=0.3)
    fig.colorbar(cf, ax=ax, label="Pad top Z (mm)").ax.tick_params(labelsize=10)

    # Scatter the 42 measurement points as navy dots
    # .ravel() flattens the 6×7 grid arrays to 42-element lists
    ax.scatter(Xg.ravel(), Yg.ravel(), color="navy", s=28, zorder=6,
               edgecolors="white", linewidths=0.5, label="Grid points")

    # Draw the rectangular pad boundary
    bx = [X_VALS[0], X_VALS[-1], X_VALS[-1], X_VALS[0], X_VALS[0]]
    by = [Y_VALS[0], Y_VALS[0],  Y_VALS[-1], Y_VALS[-1], Y_VALS[0]]
    ax.plot(bx, by, "k-", lw=1.5, alpha=0.4, label="Pad boundary")

    ax.set_xlabel("X (mm)   ← left  |  right →", fontsize=12)
    ax.set_ylabel("Y (mm)   ← tail  |  withers →", fontsize=12)
    ax.set_xticks(X_VALS); ax.set_yticks(Y_VALS)
    hn = f" — {horse_name}" if horse_name.strip() else ""
    ax.set_title(f"Pad Top Surface — Bird's Eye{hn}\n"
                 "Z_top at same (X,Y) grid as horse_measure",
                 fontsize=12, fontweight="bold", color=NAVY)
    ax.legend(fontsize=9, loc="lower right")
    ax.set_aspect("equal")   # equal axis scales so the rectangle isn't distorted
    fig.tight_layout()
    return _save_fig(fig)


def chart_thickness_map(geo, horse_name=""):
    """
    Chart 5 — The visual render thickness field (T_render) across the pad.

    Shows how the fillet (edge taper) and corner radius taper reduce the
    pad thickness toward zero at the boundary, giving the pad a smooth
    bevelled edge rather than a sharp right-angle.  Numeric labels at
    each grid point show the exact thickness value.

    Note: this map shows T_render (the visual taper field), not T_grid
    (which is always exactly thickness_mm at every measured point and is
    what appears in the Results data table).
    """
    xa     = np.array(X_VALS, float)
    ya_asc = np.array(Y_VALS[::-1], float)
    T  = geo["T"]    # visual render thickness field (6×7 array)
    Xg = geo["Xg"]
    Yg = geo["Yg"]

    # Dense grid for smooth contour plotting
    xf = np.linspace(xa[0], xa[-1], 200)
    yf = np.linspace(ya_asc[0], ya_asc[-1], 200)
    Xu, Yu = np.meshgrid(xf, yf)

    # Interpolate thickness to fine grid
    if SCIPY_OK:
        spl = RectBivariateSpline(ya_asc, xa, T[::-1,:], kx=3, ky=3)
        Tu  = spl.ev(Yu.ravel(), Xu.ravel()).reshape(Yu.shape)
    else:
        # Bilinear fallback when scipy is not installed
        from numpy import interp
        T_asc = T[::-1,:]
        Tu = np.zeros(Yu.shape)
        for ri_f, yq in enumerate(yf):
            ri_lo = max(0, np.searchsorted(ya_asc, yq)-1)
            ri_lo = min(ri_lo, len(ya_asc)-2)
            ty = (yq - ya_asc[ri_lo]) / (ya_asc[ri_lo+1] - ya_asc[ri_lo])
            Tu[ri_f,:] = interp(xf, xa,
                                 (1-ty)*T_asc[ri_lo,:] + ty*T_asc[ri_lo+1,:])

    fig, ax = plt.subplots(figsize=(8, 7))
    fig.patch.set_facecolor(WHITE)
    ax.set_facecolor(BG)

    # "YlOrBr" = Yellow→Orange→Brown colour map (light=thin, dark=thick)
    cf = ax.contourf(Xu, Yu[::-1,:], Tu[::-1,:], levels=12, cmap="YlOrBr")
    ax.contour( Xu, Yu[::-1,:], Tu[::-1,:], levels=12,
                colors="k", linewidths=0.2, alpha=0.3)
    fig.colorbar(cf, ax=ax, label="Local thickness (mm)").ax.tick_params(labelsize=10)

    # Label each of the 42 grid points with its exact thickness value.
    # ax.text() places text at a given (x, y) data coordinate.
    # bbox adds a small rounded white box so text is readable over the colours.
    for ri in range(len(Y_VALS)):
        for ci in range(len(X_VALS)):
            ax.text(X_VALS[ci], Y_VALS[ri], f"{T[ri,ci]:.1f}",
                    ha="center", va="center", fontsize=8.5, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white",
                              alpha=0.65, ec="none"))

    ax.set_xlabel("X (mm)   ← left  |  right →", fontsize=12)
    ax.set_ylabel("Y (mm)   ← tail  |  withers →", fontsize=12)
    ax.set_xticks(X_VALS); ax.set_yticks(Y_VALS)
    hn = f" — {horse_name}" if horse_name.strip() else ""
    ax.set_title(f"Thickness Map{hn}\n"
                 f"Nominal {geo['thickness_mm']:.0f} mm  ·  "
                 f"Fillet {geo['fillet_mm']:.0f} mm  ·  "
                 f"Corner R {geo['corner_radius_mm']:.0f} mm",
                 fontsize=11, fontweight="bold", color=NAVY)
    ax.set_aspect("equal")
    fig.tight_layout()
    return _save_fig(fig)


def generate_all_charts(geo, horse_name=""):
    """
    Generate all 5 charts as temporary PNG files and return their paths.
    Called by Save PDF to produce images that are embedded in the report.
    The caller must delete the temp files after use.
    """
    return (chart_analytical_3d(geo, horse_name),    # Chart 1 — 3D + normals
            chart_realistic_3d(geo, horse_name),     # Chart 2 — realistic felt
            chart_cross_sections(geo, horse_name),   # Chart 3 — cross sections
            chart_top_contour(geo, horse_name),      # Chart 4 — bird's eye map
            chart_thickness_map(geo, horse_name))    # Chart 5 — thickness map


# =============================================================================
# SECTION 6 — INTERACTIVE 3-D WINDOW
# =============================================================================
# The "Agg" matplotlib backend renders to PNG files (no screen window).
# For a live rotatable window we need the "TkAgg" backend, which integrates
# matplotlib with the tkinter window system.
#
# We switch to TkAgg just for this window, then switch back to Agg afterwards
# so the rest of the program (chart generation) continues to work correctly.
#
# How 3D interaction works in matplotlib:
#   The figure opens in a normal OS window.  The user can:
#     • Left-click drag  — rotate the view around X and Z axes
#     • Right-click drag or scroll wheel — zoom in/out
#     • Middle-click drag — pan the view
#   Each subplot (ax1, ax2) rotates independently because matplotlib tracks
#   mouse position per-axes and calls ax.view_init() to update the angle.

def open_interactive_3d(geo, horse_name=""):
    """
    Open a live two-panel rotatable 3D window.

    Left panel  — Analytical view: horse-back heatmap + felt top + 42 normals.
    Right panel — Realistic felt: withers-end angle showing the rocker curve.

    Both panels use solid surfaces on a dense regular grid for smoothness.
    Drag each panel independently with the mouse to rotate it.
    """
    # Save the current backend so we can restore it after this window closes
    import matplotlib
    orig = matplotlib.get_backend()
    try:
        matplotlib.use("TkAgg")   # switch to interactive backend
        import importlib, matplotlib.pyplot as _plt
        # importlib.reload() forces matplotlib.pyplot to re-initialise with TkAgg
        # Without this, plt would still be using the old Agg backend
        importlib.reload(_plt)
    except Exception:
        # If TkAgg isn't available (headless server, missing tkinter), revert
        matplotlib.use(orig)
        messagebox.showwarning("Interactive 3-D",
            "TkAgg backend unavailable — use 2-D Charts or save PDF instead.")
        return

    from matplotlib.colors import LinearSegmentedColormap

    # Build the smooth 150×175 fine grid — same as the static charts
    Xu_p, Yu_p, Zbu_p, Zpu_p = _build_regular_fine_grids(geo)
    t  = geo["thickness_mm"]
    hn = f" — {horse_name}" if horse_name.strip() else ""

    # Create a wide figure to fit two panels side by side
    fig = _plt.figure(figsize=(17, 8))
    fig.canvas.manager.set_window_title(
        "Saddle Pad — Interactive 3-D  (drag each panel to rotate independently)")
    fig.patch.set_facecolor(WHITE)

    # Three custom felt colour maps (light sage greens and dark olive)
    fta = LinearSegmentedColormap.from_list("fta",["#A8B498","#C4D4B0","#DCE8CC"])
    ftr = LinearSegmentedColormap.from_list("ftr",["#A8B498","#C0CEB0","#D4E0C8"])
    fbr = LinearSegmentedColormap.from_list("fbr",["#505840","#6A7258","#808A70"])

    # ── Left panel: Analytical view with normal vectors ───────────────────────
    # add_subplot(121) = 1 row, 2 columns, first panel
    ax1 = fig.add_subplot(121, projection="3d")
    # sb = the bottom surface object, needed for the colour bar
    sb  = ax1.plot_surface(Xu_p, Yu_p, Zbu_p, cmap="RdYlGn_r",
                           alpha=0.88, edgecolor='none', antialiased=True, shade=True)
    ax1.plot_surface(Xu_p, Yu_p, Zpu_p, cmap=fta,
                     alpha=1.00, edgecolor='none', antialiased=True, shade=True)
    _draw_side_walls(ax1, geo, "#9AAA88", edgecolor="#1E2E10")
    # Dark edge binding around the top perimeter
    for xr,yr,zr in [(Xu_p[0,:],Yu_p[0,:],Zpu_p[0,:]),(Xu_p[-1,:],Yu_p[-1,:],Zpu_p[-1,:]),
                      (Xu_p[:,0],Yu_p[:,0],Zpu_p[:,0]),(Xu_p[:,-1],Yu_p[:,-1],Zpu_p[:,-1])]:
        ax1.plot(xr, yr, zr, color="#1A2810", lw=2.5, zorder=10)
    _draw_normal_vectors(ax1, geo)   # all 42 orange normal vectors
    _set_tight_z(ax1, Zbu_p, Zpu_p)
    fig.colorbar(sb, ax=ax1, shrink=0.26, aspect=8, pad=0.08
                 ).set_label("Horse-back Z (mm)", fontsize=9)
    ax1.set_facecolor("#EAE8E0")

    # ── Right panel: Realistic felt, withers-end view ─────────────────────────
    # add_subplot(122) = 1 row, 2 columns, second panel
    ax2 = fig.add_subplot(122, projection="3d")
    ax2.plot_surface(Xu_p, Yu_p, Zbu_p, cmap=fbr,
                     alpha=0.88, edgecolor='none', antialiased=True, shade=True)
    ax2.plot_surface(Xu_p, Yu_p, Zpu_p, cmap=ftr,
                     alpha=1.00, edgecolor='none', antialiased=True, shade=True)
    _draw_side_walls(ax2, geo, "#9AAA80", edgecolor="#1E2E10")
    for xr,yr,zr in [(Xu_p[0,:],Yu_p[0,:],Zpu_p[0,:]),(Xu_p[-1,:],Yu_p[-1,:],Zpu_p[-1,:]),
                      (Xu_p[:,0],Yu_p[:,0],Zpu_p[:,0]),(Xu_p[:,-1],Yu_p[:,-1],Zpu_p[:,-1])]:
        ax2.plot(xr, yr, zr, color="#1A2810", lw=2.5, zorder=10)
    _set_tight_z(ax2, Zbu_p, Zpu_p)
    ax2.set_facecolor("#EAE8E0")

    # ── Labels on both panels ─────────────────────────────────────────────────
    # Iterate over both axes with their individual titles and camera angles
    for ax, ttl, elev, azim in [
        (ax1, f"Analytical{hn}\nOrange = 42 normals  ·  {t:.0f} mm", 28, -45),
        (ax2, f"Realistic Felt{hn}\nWithers-end view — rocker visible  ·  {t:.0f} mm", 22, 15),
    ]:
        ax.set_xlabel("X (mm)", fontsize=9, labelpad=4)
        ax.set_ylabel("Y (mm)", fontsize=9, labelpad=4)
        ax.set_zlabel("Z (mm)", fontsize=9, labelpad=4)
        ax.set_xticks(X_VALS); ax.set_xticklabels([f"{v:+d}" for v in X_VALS], fontsize=7)
        ax.set_yticks(Y_VALS); ax.set_yticklabels([f"{v:+d}" for v in Y_VALS], fontsize=7)
        ax.set_title(ttl, fontsize=9, fontweight="bold", color=NAVY, pad=8)
        ax.view_init(elev=elev, azim=azim)   # set initial camera angle

    fig.suptitle(f"Saddle Pad  ·  {t:.0f} mm  ·  Drag each panel independently",
                 fontsize=11, fontweight="bold", color=NAVY, y=0.99)
    fig.text(0.5, 0.005,
             "Drag = rotate  ·  Scroll = zoom  ·  Middle-drag = pan",
             ha="center", fontsize=10, color=DK_GRAY)
    # Use subplots_adjust instead of tight_layout (avoids 3D warning)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.04,
                        wspace=0.10)
    # block=False means the window opens without freezing the main GUI
    _plt.show(block=False)

    # Restore the Agg backend so subsequent chart generation still works
    try:
        matplotlib.use(orig)
        import importlib
        importlib.reload(plt)
    except Exception:
        pass


# =============================================================================
# SECTION 7 — PDF BUILDER
# =============================================================================
# reportlab uses a "story" model: you build a Python list of "flowable"
# objects (paragraphs, tables, images, page breaks, spacers), then call
# doc.build(story) and reportlab places them on pages automatically.
#
# Key reportlab concepts:
#   SimpleDocTemplate — the document container; sets page size and margins
#   Paragraph         — a block of styled text
#   Table / TableStyle — a grid of cells with colour and font rules
#   Spacer            — empty vertical space between elements
#   PageBreak         — force a new page
#   HRFlowable        — a horizontal ruled line
#   RLImage           — an image embedded in the PDF
#
# Colours in reportlab: colors.Color(r, g, b) where r/g/b are 0.0–1.0.
# We convert our hex values: 0x0C/255 = 12/255 ≈ 0.047

def build_pdf(horse_Z, geo, chart_paths, out_path, horse_name="", calc_date=""):
    """
    Build a multi-page PDF report and write it to out_path.

    Parameters
    ----------
    horse_Z     : list[list[float]] — 6×7 horse back Z values for the table
    geo         : geometry dict from inflate_saddle_pad()
    chart_paths : tuple of 5 PNG file paths (Charts 1–5)
    out_path    : str — full file path where the PDF will be saved
    horse_name  : str — optional horse name for the report header
    calc_date   : str — optional date string
    """
    # Unpack the 5 chart image paths
    p1, p2, p3, p4, p5 = chart_paths

    # ── reportlab colours (converted from our hex palette) ───────────────────
    # colors.Color takes r, g, b each as a float 0.0–1.0
    # 0x0C/255 means: take hex value 0x0C (=12 decimal), divide by 255
    RN   = colors.Color(0x0C/255, 0x44/255, 0x7C/255)   # navy (headers)
    RS   = colors.Color(0x18/255, 0x5F/255, 0xA5/255)   # steel blue
    RG   = colors.Color(0xD3/255, 0xD1/255, 0xC7/255)   # mid gray (grid lines)
    RLB  = colors.Color(0xE6/255, 0xF1/255, 0xFB/255)   # light blue (cells)
    RLT  = colors.Color(0xE1/255, 0xF5/255, 0xEE/255)   # light teal
    RLC  = colors.Color(0xFA/255, 0xEC/255, 0xE7/255)   # light coral
    RLA  = colors.Color(0xFA/255, 0xEE/255, 0xDA/255)   # light amber
    RA   = colors.Color(0xBA/255, 0x75/255, 0x17/255)   # amber
    RBR  = colors.Color(0x8B/255, 0x5E/255, 0x3C/255)   # brown
    RLBR = colors.Color(0xF5/255, 0xDE/255, 0xB3/255)   # light brown

    def rcc(z, warm=False):
        """
        Pick a reportlab cell background colour based on a Z value.
        warm=False: teal/amber/coral scale (for horse-back table).
        warm=True:  amber/coral scale (for pad-top table).
        """
        try: z = float(z)
        except: return colors.pink   # invalid value → pink warning
        if warm: return RLA if z >= 0 else RLC
        return RLT if z > 0 else (RLC if z < -15 else RLA)

    # ── Document setup ────────────────────────────────────────────────────────
    # RL_MM = 1mm in reportlab points (1 point = 1/72 inch, 1mm ≈ 2.83 points)
    doc = SimpleDocTemplate(out_path, pagesize=A4,
          leftMargin=18*RL_MM, rightMargin=18*RL_MM,
          topMargin=18*RL_MM,  bottomMargin=18*RL_MM)
    W  = doc.width       # usable page width after margins
    st = getSampleStyleSheet()   # built-in styles: "Title", "Normal", "Heading2", ...

    # Define custom paragraph styles (inherit from a built-in, then override)
    Ts   = ParagraphStyle("T",   parent=st["Title"],   fontSize=22, textColor=RN,
                          spaceAfter=6, alignment=TA_CENTER, fontName="Helvetica-Bold")
    Ss   = ParagraphStyle("S",   parent=st["Normal"],  fontSize=11, textColor=RS,
                          spaceAfter=3, alignment=TA_CENTER)
    SECs = ParagraphStyle("SEC", parent=st["Heading2"],fontSize=12, textColor=RN,
                          spaceBefore=8, spaceAfter=3, fontName="Helvetica-Bold")
    Cs   = ParagraphStyle("C",   parent=st["Normal"],  fontSize=10, textColor=RS,
                          alignment=TA_CENTER, spaceAfter=6)

    # story = the ordered list of elements to flow into the PDF
    story = []
    story.append(Spacer(1, 8*RL_MM))                              # top margin space
    story.append(Paragraph("Custom Saddle Pad Design", Ts))       # main title
    story.append(Paragraph("True 3D Normal Inflation — Chapter 2 of Horse Measure", Ss))
    story.append(Spacer(1, 4*RL_MM))

    # ── Info table (horse name, date, parameters) ─────────────────────────────
    nd = horse_name.strip() or "—"   # "—" if no horse name entered
    dd = calc_date.strip()  or "—"
    gt = datetime.datetime.now().strftime("%d %B %Y  %H:%M")   # e.g. "18 March 2026  14:30"
    idat = [["Horse Name:",     nd],
            ["Calculation Date:", dd],
            ["Generated:",       gt],
            ["Thickness:",       f"{geo['thickness_mm']:.1f} mm"],
            ["Corner Radius:",   f"{geo['corner_radius_mm']:.1f} mm"],
            ["Edge Fillet:",     f"{geo['fillet_mm']:.1f} mm"],
            ["Grid:",            f"X {X_VALS[0]:+d}…{X_VALS[-1]:+d}  ·  "
                                 f"Y {Y_VALS[-1]:+d}…{Y_VALS[0]:+d}  ·  42 pts"],
            ["Inflation:",       "P_top = P_bottom + thickness × N̂  (true 3D)"]]

    # Table() takes a list-of-lists (rows of cells) and column widths
    it = Table(idat, colWidths=[W*0.38, W*0.62])
    # TableStyle rules: each tuple is ("PROPERTY", (col1,row1), (col2,row2), value)
    # (-1,-1) means "last column/row"
    it.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (0,-1), RN),              # left col: navy background
        ("TEXTCOLOR",  (0,0), (0,-1), colors.white),     # left col: white text
        ("FONTNAME",   (0,0), (0,-1), "Helvetica-Bold"),
        ("BACKGROUND", (1,0), (1,0),  RLA),              # horse name cell: amber
        ("TEXTCOLOR",  (1,0), (1,0),  RA),
        ("FONTNAME",   (1,0), (1,0),  "Helvetica-Bold"),
        ("FONTSIZE",   (1,0), (1,0),  13),
        ("BACKGROUND", (1,1), (1,-1), RLB),              # other right cells: light blue
        ("TEXTCOLOR",  (1,1), (1,-1), RN),
        ("FONTNAME",   (1,1), (1,-1), "Helvetica"),
        ("FONTSIZE",   (0,0), (-1,-1), 11),
        ("GRID",       (0,0), (-1,-1), 0.5, RG),         # thin grid lines
        ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
        ("LEFTPADDING",(0,0), (-1,-1), 10)]))
    story.append(it)
    story.append(HRFlowable(width="100%", thickness=2, color=RN,
                             spaceAfter=8, spaceBefore=6))

    # Add coordinate diagram if horse_axes.png exists in the assets folder
    hp = os.path.join(ASSETS_DIR, "horse_axes.png")
    if os.path.exists(hp):
        story.append(Paragraph("Coordinate System Reference", SECs))
        hi = RLImage(hp)
        # Scale the image to 60% of page width, keeping the aspect ratio
        hi.drawWidth  = W * 0.60
        hi.drawHeight = hi.imageHeight * (W * 0.60 / hi.imageWidth)
        story.append(hi)
        story.append(Spacer(1, 3*RL_MM))

    story.append(PageBreak())   # data tables go on a new page

    # ── Reusable table builder ────────────────────────────────────────────────
    def mktbl(Zr, hbg, lbl, warm=False):
        """
        Build and append a colour-coded 6×7 Z-value table to the story.

        Zr   : list[list] — the 6×7 Z values to display
        hbg  : reportlab colour — header/row-label background
        lbl  : str — section heading above the table
        warm : bool — True for pad-top colour scale, False for horse-back scale
        """
        story.append(Paragraph(lbl, SECs))

        # Build the table data: first row = column headers, then data rows
        td = [["Y\\X"] + [f"X={x:+d}" for x in X_VALS]]
        for ri, y in enumerate(Y_VALS):
            td.append([f"Y={y:+d}"] + [str(Zr[ri][ci]) for ci in range(len(X_VALS))])

        # Equal column widths: total width ÷ number of columns (8 = 1 label + 7 data)
        cw = W / (len(X_VALS) + 1)
        t  = Table(td, colWidths=[cw] * (len(X_VALS) + 1))

        # Style commands: header row navy, first column navy, data cells colour-coded
        cmds = [
            ("BACKGROUND", (0,0), (-1,0), hbg),   # header row background
            ("TEXTCOLOR",  (0,0), (-1,0), colors.white),
            ("FONTNAME",   (0,0), (-1,0), "Helvetica-Bold"),
            ("BACKGROUND", (0,1), (0,-1), hbg),   # Y-label column background
            ("TEXTCOLOR",  (0,1), (0,-1), colors.white),
            ("FONTNAME",   (0,1), (0,-1), "Helvetica-Bold"),
            ("FONTSIZE",   (0,0), (-1,-1), 10),
            ("ALIGN",      (0,0), (-1,-1), "CENTER"),
            ("VALIGN",     (0,0), (-1,-1), "MIDDLE"),
            ("GRID",       (0,0), (-1,-1), 0.4, RG),
            ("TOPPADDING", (0,0), (-1,-1), 3),
            ("BOTTOMPADDING",(0,0),(-1,-1), 3),
        ]
        # Colour each data cell individually based on its Z value
        for ri in range(len(Y_VALS)):
            for ci in range(len(X_VALS)):
                cmds.append(("BACKGROUND", (ci+1, ri+1), (ci+1, ri+1),
                              rcc(Zr[ri][ci], warm)))
        t.setStyle(TableStyle(cmds))
        story.append(t)
        story.append(Spacer(1, 4*RL_MM))

        # Summary statistics row below the table
        fl = [float(Zr[r][c]) for r in range(len(Y_VALS))
                               for c in range(len(X_VALS))]
        stats = [[f"Min: {min(fl):.1f}",   f"Max: {max(fl):.1f}",
                  f"Mean: {sum(fl)/len(fl):.1f}", f"Points: {len(fl)}",
                  "X span: 300 mm",         "Y span: 500 mm"]]
        bgc = RLBR if warm else RLB
        fgc = RBR  if warm else RN
        st2 = Table(stats, colWidths=[W/6]*6)
        st2.setStyle(TableStyle([
            ("BACKGROUND",   (0,0), (-1,-1), bgc),
            ("FONTNAME",     (0,0), (-1,-1), "Helvetica-Bold"),
            ("FONTSIZE",     (0,0), (-1,-1), 10),
            ("ALIGN",        (0,0), (-1,-1), "CENTER"),
            ("GRID",         (0,0), (-1,-1), 0.4, RG),
            ("TOPPADDING",   (0,0), (-1,-1), 3),
            ("BOTTOMPADDING",(0,0), (-1,-1), 3),
            ("TEXTCOLOR",    (0,0), (-1,-1), fgc)]))
        story.append(st2)

    # Add the two data tables
    mktbl(horse_Z, RS,
          "Horse Back Z (mm) — Measured Points, Pad Bottom")
    story.append(Spacer(1, 6*RL_MM))
    mktbl([[round(float(geo["Z_top"][ri,ci]), 2) for ci in range(len(X_VALS))]
           for ri in range(len(Y_VALS))],
          RBR,
          "Pad Top Z (mm) — Vertical Ray Through 3D Inflated Surface",
          warm=True)

    # Summary statistics beneath the pad-top table
    story.append(Spacer(1, 4*RL_MM))
    fh = [float(horse_Z[r][c]) for r in range(len(Y_VALS)) for c in range(len(X_VALS))]
    fp = [float(geo["Z_top"][ri,ci]) for ri in range(len(Y_VALS)) for ci in range(len(X_VALS))]
    z_offs = [p-h for p,h in zip(fp,fh)]
    mt     = sum(z_offs) / len(z_offs)   # mean Z offset
    mean_nz = float(geo["Nz"].mean())    # mean cosine of surface slope
    ts2 = Table([[f"Nominal 3D thickness: {geo['thickness_mm']:.1f} mm",
                  f"Mean Z offset: {mt:.2f} mm  (= t × cos(slope))",
                  f"Corner R: {geo['corner_radius_mm']:.1f} mm",
                  f"Edge fillet: {geo['fillet_mm']:.1f} mm"]],
                colWidths=[W/4]*4)
    ts2.setStyle(TableStyle([
        ("BACKGROUND",   (0,0), (-1,-1), RLBR),
        ("FONTNAME",     (0,0), (-1,-1), "Helvetica-Bold"),
        ("FONTSIZE",     (0,0), (-1,-1), 10),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("GRID",         (0,0), (-1,-1), 0.4, RG),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("TEXTCOLOR",    (0,0), (-1,-1), RBR)]))
    story.append(ts2)

    # ── One chart per page ────────────────────────────────────────────────────
    for ip, ttl, cap in [
        (p1, "Chart 1 — Analytical 3-D",
             "Heatmap = horse-back mating surface  ·  Felt = inflated top"),
        (p2, "Chart 2 — Realistic Felt Render",
             "Grey-green felt  ·  Dark edge binding  ·  True 3D shape"),
        (p3, "Chart 3 — Cross-Section Profiles",
             "Solid = pad top  ·  Dashed = horse back  ·  Same X,Y as horse_measure"),
        (p4, "Chart 4 — Pad Top Contour",
             "Z values at original (X,Y) grid — vertical ray intersection"),
        (p5, "Chart 5 — Thickness Map",
             "Nominal in interior  ·  Tapering at edges and corners"),
    ]:
        story.append(PageBreak())
        story.append(Paragraph(ttl, SECs))
        story.append(HRFlowable(width="100%", thickness=1, color=RS, spaceAfter=5))

        # Load the PNG and scale it to fit the page width
        im = RLImage(ip)
        iw, ih = im.imageWidth, im.imageHeight
        im.drawWidth  = W
        im.drawHeight = ih * (W / iw)   # maintain aspect ratio

        # If the image is taller than 82% of the page, scale it down
        mh = doc.height * 0.82
        if im.drawHeight > mh:
            s = mh / im.drawHeight
            im.drawWidth  *= s
            im.drawHeight *= s

        story.append(im)
        story.append(Spacer(1, 3*RL_MM))
        story.append(Paragraph(cap, Cs))   # caption below each chart

    # Build the PDF — reportlab places all story elements into pages
    doc.build(story)

# =============================================================================
# SECTION 8 — CSV EXPORT
# =============================================================================

def save_pad_csv(horse_Z, geo, out_path, horse_name="", calc_date=""):
    """
    Export all 42 pad geometry points to a CSV file.

    CSV = Comma-Separated Values: a plain text format where each line is
    a row of data and values are separated by commas.  It opens in Excel
    and can be read by almost any data analysis program.

    File structure:
      • Rows 1–10: metadata (Field/Value pairs describing the run)
      • Row 11: blank separator
      • Row 12: column headers
      • Rows 13–54: 42 data rows (6 Y × 7 X positions)

    Columns:  X, Y, Z_bottom, Z_top, Z_offset, Nx, Ny, Nz
    """
    Zb = geo["Z_bottom"]   # 6×7 horse back Z
    Zt = geo["Z_top"]      # 6×7 pad top Z (full thickness, same X,Y as horse_measure)
    Nx = geo["Nx"]         # 6×7 normal X components
    Ny = geo["Ny"]         # 6×7 normal Y components
    Nz = geo["Nz"]         # 6×7 normal Z components

    # open() in "w" mode creates (or overwrites) the file.
    # newline="" prevents Python from adding extra newlines on Windows.
    # csv.writer() handles quoting and escaping automatically.
    with open(out_path, "w", newline="") as f:
        w = csv.writer(f)

        # Metadata block — Field/Value pairs readable in Excel and any parser
        w.writerow(["Field", "Value", "", "", "", "", "", ""])
        w.writerow(["Report",
                    "Saddle Pad Coordinates — True 3D Normal Inflation",
                    "", "", "", "", "", ""])
        w.writerow(["Horse",            horse_name or "—", "", "", "", "", "", ""])
        w.writerow(["Calculation Date", calc_date  or "—", "", "", "", "", "", ""])
        w.writerow(["Generated",
                    datetime.datetime.now().strftime("%d %B %Y %H:%M"),
                    "", "", "", "", "", ""])
        w.writerow(["Nominal thickness (mm)",
                    f"{geo['thickness_mm']:.1f}",  "", "", "", "", "", ""])
        w.writerow(["Corner radius (mm)",
                    f"{geo['corner_radius_mm']:.1f}", "", "", "", "", "", ""])
        w.writerow(["Edge fillet (mm)",
                    f"{geo['fillet_mm']:.1f}",  "", "", "", "", "", ""])
        w.writerow(["Inflation",
                    "P_top = P_bottom + thickness x N_hat", "", "", "", "", "", ""])
        w.writerow(["Z_top method",
                    "Vertical ray intersection with inflated surface",
                    "", "", "", "", "", ""])
        w.writerow([])   # blank row separating metadata from data

        # Column headers
        w.writerow(["X", "Y", "Z_bottom", "Z_top", "Z_offset", "Nx", "Ny", "Nz"])

        # Data rows: iterate every (Y, X) combination = 6 × 7 = 42 rows
        # round() limits precision: 3 decimal places for Z, 6 for normals
        for ri, y in enumerate(Y_VALS):
            for ci, x in enumerate(X_VALS):
                zb = round(float(Zb[ri,ci]), 3)
                zt = round(float(Zt[ri,ci]), 3)
                w.writerow([x, y, zb, zt,
                             round(zt - zb, 3),          # Z_offset = Z_top - Z_bottom
                             round(float(Nx[ri,ci]), 6),  # Nx (6 decimals for precision)
                             round(float(Ny[ri,ci]), 6),
                             round(float(Nz[ri,ci]), 6)])


# =============================================================================
# SECTION 9 — SCROLLABLE FRAME  (tkinter helper widget)
# =============================================================================
# tkinter does not have a built-in scrollable container.  We build one by:
#   1. Creating a Canvas widget (a low-level drawing area that supports scrolling)
#   2. Placing a regular Frame inside the canvas as a "window"
#   3. Attaching a Scrollbar that moves the canvas view
#   4. Binding mouse wheel events to scroll the canvas
#
# The "inner" attribute is the Frame where you add child widgets.
# The canvas handles the scrolling; the inner frame just holds the children.

class ScrollableFrame(tk.Frame):
    """
    A tkinter Frame with a vertical scrollbar.

    Usage:
        sf = ScrollableFrame(parent)
        sf.pack(fill="both", expand=True)
        tk.Label(sf.inner, text="Hello").pack()   # add children to sf.inner
    """
    def __init__(self, parent, bg=BG, **kw):
        super().__init__(parent, bg=bg, **kw)   # initialise the outer Frame

        # Create a Canvas for scrollable content area
        cv = tk.Canvas(self, bg=bg, highlightthickness=0)
        # Create a Scrollbar linked to the canvas's yview method
        sb = ttk.Scrollbar(self, orient="vertical", command=cv.yview)
        # "inner" is the Frame that holds actual content — users add widgets here
        self.inner = tk.Frame(cv, bg=bg)

        # Link the canvas and scrollbar together
        cv.configure(yscrollcommand=sb.set)

        # Pack the scrollbar on the right, canvas on the left taking all space
        sb.pack(side="right", fill="y")
        cv.pack(side="left",  fill="both", expand=True)

        # Place the inner Frame at the top-left of the canvas
        # create_window() embeds a widget inside the canvas
        win = cv.create_window((0, 0), window=self.inner, anchor="nw")

        # When inner frame content changes size, update the scroll region
        # scrollregion tells the canvas how large the scrollable area is
        self.inner.bind("<Configure>",
                        lambda e: cv.configure(scrollregion=cv.bbox("all")))

        # When the canvas itself is resized, stretch the inner frame to match
        cv.bind("<Configure>",
                lambda e: cv.itemconfig(win, width=e.width))

        # Mouse wheel scrolling — only active while cursor is over THIS frame.
        # bind_all() makes the binding global; unbind_all() removes it.
        # We activate/deactivate on Enter/Leave so two open scroll frames
        # don't fight each other for the scroll events.
        def _on_scroll(e):
            cv.yview_scroll(int(-1 * (e.delta / 120)), "units")
        cv.bind("<Enter>", lambda e: cv.bind_all("<MouseWheel>", _on_scroll))
        cv.bind("<Leave>", lambda e: cv.unbind_all("<MouseWheel>"))


# =============================================================================
# SECTION 10 — MAIN APPLICATION (GUI)
# =============================================================================
# OBJECT-ORIENTED DESIGN:
#   This application is built as a class (SaddlePadApp) that inherits from
#   tk.Tk — the main tkinter window.  "Inheriting" means SaddlePadApp gets
#   all the abilities of tk.Tk (window management, event loop, etc.) and we
#   add our own methods on top.
#
# How tkinter GUIs work:
#   1. Create widgets (Label, Button, Entry, Frame, Notebook, etc.)
#   2. Pack/grid/place them to position them in the window
#   3. Bind commands (functions) to buttons and events
#   4. Call mainloop() — this starts the event loop, which waits for user
#      actions (clicks, keypresses) and calls the bound functions
#
# THREADING:
#   Computing charts and PDFs takes several seconds.  Running them on the
#   main thread would freeze the window (unresponsive, no updates).
#   We use threading.Thread() to run slow tasks in the background.
#   The background thread calls self.after(0, function) to safely update
#   GUI widgets from the main thread (tkinter is not thread-safe).

class SaddlePadApp(tk.Tk):
    """
    The main application window.

    Inherits from tk.Tk — so this IS the root window, not a child of one.
    All other widgets are children of this window.

    State held by the class:
      self._geo          — the geometry dict from inflate_saddle_pad(), or None
      self.z_vars        — 6×7 grid of tk.StringVar for the horse-back Z table
      self.pad_z_vars    — 6×7 grid of tk.StringVar for the pad-top Z table
      self.thickness_var — tk.StringVar for the thickness entry
      (and similar for other parameters)
    """

    def __init__(self):
        """
        Initialise the window, create all state variables, build the GUI.
        __init__ runs automatically when you write SaddlePadApp().
        """
        super().__init__()   # call tk.Tk.__init__() to set up the window

        self.title("Saddle Pad Designer  —  Chapter 2  (v5)")
        self.configure(bg=BG)
        self.resizable(True, True)    # allow user to resize the window
        self.minsize(900, 640)        # minimum window size in pixels

        # tk.StringVar is a special tkinter variable that widgets can observe.
        # When its value changes, any linked Entry or Label updates automatically.
        self.horse_name_var    = tk.StringVar(value="")
        self.calc_date_var     = tk.StringVar(
                                     value=datetime.date.today().strftime("%d %B %Y"))
        self.thickness_var     = tk.StringVar(value=str(DEFAULT_THICKNESS_MM))
        self.corner_radius_var = tk.StringVar(value=str(DEFAULT_CORNER_RADIUS_MM))
        self.fillet_var        = tk.StringVar(value=str(DEFAULT_FILLET_MM))

        # 6×7 grids of StringVars — one per cell of the data tables
        # List comprehension inside list comprehension = nested 2D list
        self.z_vars = [[tk.StringVar(value=str(DEFAULT_Z[ri][ci]))
                        for ci in range(len(X_VALS))]
                       for ri in range(len(Y_VALS))]
        self.pad_z_vars = [[tk.StringVar(value="—")
                            for ci in range(len(X_VALS))]
                           for ri in range(len(Y_VALS))]

        self._geo = None   # no geometry computed yet — set by _compute()

        # Build all GUI sections (order matters — toolbar needs status_var)
        self._build_header()
        self._build_notebook()
        self._build_toolbar()
        self._center_window()
        self._set_status("Ready — load a CSV from horse_measure.py or use defaults.")

    def _set_status(self, m):
        """Update the status bar text at the bottom of the window."""
        self.status_var.set(m)

    def _build_header(self):
        """
        Build the dark navy header bar at the top of the window.
        Contains: logo emoji, program title, and Horse Name / Date fields.
        """
        h = tk.Frame(self, bg=NAVY_DK, padx=16, pady=10)
        h.pack(fill="x")   # fill="x" stretches the frame across the full width

        # Left side: horse emoji + title text
        lo = tk.Frame(h, bg=NAVY_DK); lo.pack(side="left")
        tk.Label(lo, text="🐴", font=("Helvetica",28), bg=NAVY_DK,
                 fg=AMBER).pack(side="left", padx=(0,10))
        tf = tk.Frame(lo, bg=NAVY_DK); tf.pack(side="left")
        tk.Label(tf, text="Saddle Pad Designer",
                 font=("Helvetica",20,"bold"), fg=WHITE, bg=NAVY_DK).pack(anchor="w")
        tk.Label(tf, text="Chapter 2  —  True 3D Normal Inflation from Horse Measurements",
                 font=("Helvetica",11), fg=STEEL_LT, bg=NAVY_DK).pack(anchor="w")

        # Right side: Horse Name and Calc Date entry fields
        inf = tk.Frame(h, bg=NAVY_DK); inf.pack(side="right")
        for lbl, var in [("Horse Name:", self.horse_name_var),
                          ("Calc. Date:", self.calc_date_var)]:
            r = tk.Frame(inf, bg=NAVY_DK); r.pack(fill="x", pady=1)
            tk.Label(r, text=lbl, font=("Helvetica",11,"bold"), fg=STEEL_LT,
                     bg=NAVY_DK, width=13, anchor="e").pack(side="left")
            # textvariable= links this Entry to the StringVar;
            # changes in the Entry instantly update the StringVar and vice versa
            tk.Entry(r, textvariable=var, font=("Helvetica",11),
                     bg=BG_DARK, fg=DARK_TEXT, relief="flat",
                     width=26).pack(side="left", padx=(4,0))

    def _build_notebook(self):
        """
        Build the tabbed notebook that holds all main content tabs.
        ttk.Notebook is tkinter's built-in tabbed container.
        """
        # ttk.Style controls the visual appearance of ttk widgets
        s = ttk.Style(); s.theme_use("default")
        s.configure("TNotebook",       background=BG_DARK, borderwidth=0)
        s.configure("TNotebook.Tab",   background=BG_DARK, foreground=DK_GRAY,
                    font=("Helvetica",12,"bold"), padding=[12,6])
        # s.map sets different styles for different states (e.g. "selected")
        s.map("TNotebook.Tab",
              background=[("selected", NAVY)],
              foreground=[("selected", WHITE)])

        self.nb = ttk.Notebook(self, style="TNotebook")
        self.nb.pack(fill="both", expand=True)

        # Build each tab — each creates a Frame, adds widgets, then calls
        # self.nb.add(frame, text="Tab Name") to register it
        self._tab_instructions()
        self._tab_horse_data()
        self._tab_params()
        self._tab_results()
        self._tab_orientation()

    def _tab_instructions(self):
        """Build the Instructions tab with geometry explanation and workflow steps."""
        fr = tk.Frame(self.nb, bg=BG)
        self.nb.add(fr, text="📋 Instructions")

        # ScrollableFrame lets the content scroll if the window is too small
        sf = ScrollableFrame(fr, bg=BG)
        sf.pack(fill="both", expand=True)
        p = sf.inner   # shorthand — we add all children to sf.inner

        # Dark navy banner at the top of the tab
        ban = tk.Frame(p, bg=NAVY, padx=20, pady=14); ban.pack(fill="x")
        tk.Label(ban, text="Saddle Pad Designer v5 — True 3D Normal Inflation",
                 font=("Helvetica",17,"bold"), fg=WHITE, bg=NAVY).pack()
        tk.Label(ban,
                 text="Bottom = horse back  ·  Top = 3D normal inflation  "
                      "·  Z_top = vertical ray intersection",
                 font=("Helvetica",12), fg=STEEL_LT, bg=NAVY).pack(pady=(2,0))

        def sec(t):
            """Add a section heading with a navy underline."""
            tk.Label(p, text=t, font=("Helvetica",13,"bold"), fg=NAVY, bg=BG,
                     anchor="w", padx=20, pady=8).pack(fill="x")
            tk.Frame(p, bg=NAVY, height=2).pack(fill="x", padx=20)

        # Geometry explanation section (monospace font for the maths)
        sec("▸  Geometry")
        tk.Label(p, text=(
            "1. 42 XYZ points from horse_measure form a surface mesh — the pad BOTTOM.\n\n"
            "2. Outward unit normal N̂ at each point:\n"
            "     N_raw = (-∂z/∂x, -∂z/∂y, 1)    then   N̂ = N_raw / |N_raw|\n\n"
            "3. Inflated tip (pad TOP mesh):  P_tip = P_bottom + thickness × N̂\n"
            "     x' = x + t·Nx,    y' = y + t·Ny,    z' = z + t·Nz\n"
            "     True 3D distance |P_tip − P_bottom| = thickness  (exactly)\n\n"
            "4. Z_top table — same (X,Y) grid as horse_measure, new Z:\n"
            "     Cast a vertical ray (+Z direction) from each original (x,y).\n"
            "     Find where it intersects the inflated top surface mesh.\n"
            "     Computed via bicubic spline on the inflated tip Z values.\n\n"
            "5. Result: Z_top ≈ Z_bottom + thickness (slightly varies due to curvature)."
        ), font=("Courier",11), fg=NAVY_DK, bg=LT_BLUE,
           justify="left", padx=20, pady=12).pack(fill="x", padx=20, pady=6)

        # Step-by-step workflow
        sec("▸  Workflow")
        steps = [
            ("Step 1", NAVY,     "Load Horse Data",
             "Pre-loaded with formula defaults (same as horse_measure defaults).\n"
             "Click 'Load CSV' to import real measurements from horse_measure.py."),
            ("Step 2", STEEL,    "Set Parameters",
             "Thickness: 3D inflation distance (default 20 mm).\n"
             "Corner Radius: smooth arc at outer corners (default 10 mm).\n"
             "Edge Fillet: cosine taper zone at boundary (default 5 mm)."),
            ("Step 3", TEAL_DK,  "Compute",
             "⚡ Compute: inflates the surface, fills the Results table with Z_top values."),
            ("Step 4", PURPLE,   "View",
             "🐴 Interactive 3-D: opens two-panel rotatable 3-D window.\n"
             "🔄 2-D Charts: shows cross-sections, contour map, and thickness map."),
            ("Step 5", AMBER_DK, "Export",
             "💾 Save PDF: full report with data tables and all 5 charts.\n"
             "📊 Save CSV: X,Y,Z_bottom,Z_top,Z_offset,Nx,Ny,Nz for all 42 points."),
        ]
        for badge, col, ttl, desc in steps:
            rf = tk.Frame(p, bg=BG); rf.pack(fill="x", padx=20, pady=4)
            # Coloured badge on the left
            bf = tk.Frame(rf, bg=col, width=72)
            bf.pack(side="left", fill="y"); bf.pack_propagate(False)
            tk.Label(bf, text=badge, font=("Helvetica",11,"bold"), fg=WHITE, bg=col,
                     wraplength=65, justify="center").pack(expand=True)
            # White card on the right with title and description
            cf = tk.Frame(rf, bg=WHITE, highlightthickness=1,
                           highlightbackground=MID_GRAY)
            cf.pack(side="left", fill="both", expand=True)
            tk.Label(cf, text=ttl, font=("Helvetica",12,"bold"), fg=col, bg=WHITE,
                     anchor="w", padx=12, pady=5).pack(fill="x")
            tk.Frame(cf, bg=MID_GRAY, height=1).pack(fill="x")
            tk.Label(cf, text=desc, font=("Helvetica",11), fg=DARK_TEXT, bg=WHITE,
                     wraplength=790, justify="left", padx=12, pady=7).pack(anchor="w")
        tk.Label(p, text="", bg=BG).pack(pady=8)   # bottom padding

    def _tab_horse_data(self):
        """Build the Horse Data tab with the editable 6×7 Z grid."""
        fr = tk.Frame(self.nb, bg=BG)
        self.nb.add(fr, text="🐴 Horse Data")

        # Control bar with title and buttons
        ctrl = tk.Frame(fr, bg=BG_DARK, padx=12, pady=8); ctrl.pack(fill="x")
        tk.Label(ctrl, text="Horse Back Z Values (mm) — Pad Bottom Surface",
                 font=("Helvetica",12,"bold"), fg=NAVY, bg=BG_DARK).pack(side="left")
        # side="right" stacks buttons from the right edge
        styled_btn(ctrl, "📂 Load CSV", TEAL_DK, self._load_csv,
                   font=("Helvetica",11,"bold"), padx=10, pady=4).pack(side="right", padx=4)
        styled_btn(ctrl, "↺ Defaults", AMBER_DK, self._reset_z,
                   font=("Helvetica",11,"bold"), padx=10, pady=4).pack(side="right", padx=4)

        go = tk.Frame(fr, bg=BG); go.pack(fill="both", expand=True, padx=12, pady=8)

        # Colour legend (small coloured squares with labels)
        leg = tk.Frame(go, bg=BG); leg.pack(fill="x", pady=(0,6))
        for col, txt in [(LT_TEAL,"Z>0"), (LT_AMBER,"Z −15…0"), (LT_CORAL,"Z<−15")]:
            d = tk.Frame(leg, bg=col, width=14, height=14,
                          highlightthickness=1, highlightbackground=MID_GRAY)
            d.pack(side="left"); d.pack_propagate(False)
            tk.Label(leg, text=txt, font=("Helvetica",11),
                     fg=DARK_TEXT, bg=BG).pack(side="left", padx=(3,14))

        sf = ScrollableFrame(go, bg=BG); sf.pack(fill="both", expand=True)
        # Build the editable 6×7 grid (edit=True means Entry widgets, not Labels)
        self._build_grid(sf.inner, self.z_vars, cell_bg, cell_fg,
                         NAVY, STEEL, edit=True)

    def _tab_params(self):
        """Build the Parameters tab with the three numeric input fields."""
        fr = tk.Frame(self.nb, bg=BG)
        self.nb.add(fr, text="⚙️ Parameters")

        # place() positions the inner frame at the exact centre of the tab
        c = tk.Frame(fr, bg=BG)
        c.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(c, text="Saddle Pad Parameters",
                 font=("Helvetica",16,"bold"), fg=NAVY,
                 bg=BG).grid(row=0, column=0, columnspan=3, pady=(0,20))

        # Three rows: label | entry box | hint text
        # grid() positions widgets in a row/column layout
        for i, (lbl, var, tip) in enumerate([
            ("Thickness (mm):",     self.thickness_var,
             "3D inflation distance along surface normal.\nDefault 20 mm."),
            ("Corner Radius (mm):", self.corner_radius_var,
             "Smooth arc at outer corners.\nDefault 10 mm."),
            ("Edge Fillet (mm):",   self.fillet_var,
             "Cosine taper zone at boundary.\nDefault 5 mm."),
        ]):
            tk.Label(c, text=lbl, font=("Helvetica",13,"bold"), fg=NAVY, bg=BG,
                     anchor="e", width=22
                     ).grid(row=i+1, column=0, sticky="e", padx=(0,10), pady=10)
            tk.Entry(c, textvariable=var, font=("Helvetica",13), bg=WHITE,
                     fg=DARK_TEXT, relief="solid", justify="center", width=10
                     ).grid(row=i+1, column=1, pady=10)
            tk.Label(c, text=tip, font=("Helvetica",11), fg=DK_GRAY, bg=BG,
                     justify="left", wraplength=360
                     ).grid(row=i+1, column=2, sticky="w", padx=(14,0))

        # Separator line
        tk.Frame(c, bg=MID_GRAY, height=2
                 ).grid(row=4, column=0, columnspan=3, sticky="ew", pady=12)

        # Explanation box
        tk.Label(c, text=(f"Grid: X {X_VALS[0]:+d}…{X_VALS[-1]:+d} mm  ·  "
                           f"Y {Y_VALS[-1]:+d}…{Y_VALS[0]:+d} mm  ·  42 points\n"
                           "Inflation: P_top = P_bottom + thickness × N̂\n"
                           "Z_top table: vertical ray upward → intersection with inflated surface"),
                 font=("Helvetica",12), fg=STEEL, bg=LT_BLUE,
                 justify="left", padx=14, pady=10, wraplength=560
                 ).grid(row=5, column=0, columnspan=3, sticky="ew")

    def _tab_results(self):
        """Build the Results tab showing computed pad-top Z values."""
        fr = tk.Frame(self.nb, bg=BG)
        self.nb.add(fr, text="📐 Results")

        ctrl = tk.Frame(fr, bg=BG_DARK, padx=12, pady=8); ctrl.pack(fill="x")
        tk.Label(ctrl, text="Pad Top Z Values (mm) — Vertical Ray at Original (X,Y) Grid",
                 font=("Helvetica",12,"bold"), fg=NAVY, bg=BG_DARK).pack(side="left")

        # StringVar shown in a label — updated by _compute() when done
        self.results_info = tk.StringVar(value="Not yet computed — click ⚡ Compute.")
        tk.Label(fr, textvariable=self.results_info, font=("Helvetica",11), fg=STEEL,
                 bg=LT_BLUE, justify="left", padx=14, pady=7,
                 anchor="w").pack(fill="x", padx=12, pady=(4,0))

        # Permanent geometry note explaining why Z offset ≠ thickness
        note_txt = (
            "Note on Z offset vs thickness:  The true 3D pad thickness (measured "
            "perpendicular to the surface) is exactly the nominal value at every point.  "
            "The Z offset shown in the table is the VERTICAL height gained, which equals  "
            "thickness × cos(surface slope).  On a curved horse back the sides slope "
            "away, so cos(slope) < 1 and Z offset < thickness — this is geometrically "
            "correct, not an error."
        )
        tk.Label(fr, text=note_txt, font=("Helvetica",10,"italic"),
                 fg=DK_GRAY, bg=BG, justify="left",
                 wraplength=860, padx=14, pady=4).pack(fill="x", padx=12)

        # Colour legend for the results table
        leg = tk.Frame(fr, bg=BG, padx=12); leg.pack(fill="x", pady=(4,0))
        for col, txt in [(LT_AMBER,"Z≥0"), (LT_CORAL,"Z<0")]:
            d = tk.Frame(leg, bg=col, width=14, height=14,
                          highlightthickness=1, highlightbackground=MID_GRAY)
            d.pack(side="left"); d.pack_propagate(False)
            tk.Label(leg, text=txt, font=("Helvetica",11),
                     fg=DARK_TEXT, bg=BG).pack(side="left", padx=(3,14))

        go = tk.Frame(fr, bg=BG); go.pack(fill="both", expand=True, padx=12, pady=6)
        sf = ScrollableFrame(go, bg=BG); sf.pack(fill="both", expand=True)
        self._results_parent = sf.inner   # saved so _refresh_results() can rebuild it
        self._build_grid(sf.inner, self.pad_z_vars,
                         pad_cell_bg, pad_cell_fg, PAD_COL, PAD_COL2, edit=False)

    def _tab_orientation(self):
        """Build the Orientation tab showing the coordinate system diagram."""
        fr = tk.Frame(self.nb, bg=BG)
        self.nb.add(fr, text="🐴 Orientation")
        tk.Label(fr, text="Coordinate System",
                 font=("Helvetica",14,"bold"), fg=NAVY, bg=BG, pady=8).pack()

        # Load and display horse_axes.png if Pillow is available
        ip = os.path.join(ASSETS_DIR, "horse_axes.png")
        if PIL_AVAILABLE and os.path.exists(ip):
            try:
                img = PILImage.open(ip)
                img.thumbnail((900, 520), PILImage.LANCZOS)
                # ImageTk.PhotoImage wraps a PIL image for display in tkinter
                ph  = ImageTk.PhotoImage(img)
                lbl = tk.Label(fr, image=ph, bg=BG)
                # IMPORTANT: keep a reference to ph; Python's garbage collector
                # would delete the image if only the Label held a reference
                lbl.image = ph
                lbl.pack(pady=8)
            except Exception:
                pass   # silently skip if image loading fails

        else:
            tk.Label(fr, text="horse_axes.png not found.\nExpected at: assets/horse_axes.png",
                     font=("Helvetica",12), fg=CORAL, bg=BG).pack(pady=40)

        # Text summary of the coordinate system
        tk.Label(fr, text=(
            "X (red)   — lateral: left=−X, right=+X\n"
            "Y (green) — longitudinal: withers=Y=0, tail=−Y\n"
            "Z (blue)  — vertical: up=+Z, down=−Z\n"
            "Origin: ~50 mm behind withers on dorsal midline"
        ), font=("Helvetica",12), fg=DARK_TEXT, bg=LT_BLUE,
           justify="left", padx=16, pady=12).pack(padx=40, pady=6, fill="x")

    def _build_toolbar(self):
        """
        Build the bottom toolbar with the five action buttons and status bar.
        All buttons use our styled_btn() helper for consistent hover effects.
        """
        bar = tk.Frame(self, bg=NAVY_DK, padx=12, pady=8)
        bar.pack(fill="x", side="bottom")   # anchor to bottom of window

        btns = tk.Frame(bar, bg=NAVY_DK); btns.pack(side="left")
        for txt, bg, cmd in [
            ("⚡ Compute",         GREEN_OK, self._compute),
            ("🔄 2-D Charts",      STEEL,    self._preview),
            ("🐴 Interactive 3-D", PURPLE,   self._interactive),
            ("💾 Save PDF",        AMBER,    self._save_pdf),
            ("📊 Save CSV",        PAD_COL,  self._save_csv),
        ]:
            styled_btn(btns, txt, bg, cmd,
                       font=("Helvetica",12,"bold"),
                       padx=14, pady=7).pack(side="left", padx=4)

        # Status bar on the right side of the toolbar
        self.status_var = tk.StringVar(value="")
        tk.Label(bar, textvariable=self.status_var, font=("Helvetica",11),
                 fg=STEEL_LT, bg=NAVY_DK, anchor="e").pack(side="right", padx=6)

    def _build_grid(self, parent, zvars, bgfn, fgfn, hbg, rhbg, edit=True):
        """
        Build a 6×7 grid of cells into parent, using the given StringVar grid.

        hbg  = header background colour (column headers and top-left corner)
        rhbg = row-header background colour (the Y-label column)
        edit = True  → Entry widgets (user can type into them)
             = False → Label widgets (display-only, updated programmatically)

        Layout:
          Row 0:     corner "Y\\X" | X=-150 | X=-100 | ... | X=+150
          Row 1–6:   Y=0   | z[0,0] | z[0,1] | ... | z[0,6]
                     Y=-100 | z[1,0] | ...
                     ...
        """
        # Corner label
        tk.Label(parent, text="Y\\X", font=("Helvetica",11,"bold"),
                 fg=WHITE, bg=hbg, width=8, relief="flat",
                 padx=4, pady=6).grid(row=0, column=0, sticky="nsew",
                                       padx=1, pady=1)
        # Column headers (X values)
        for ci, xl in enumerate(X_LABELS):
            tk.Label(parent, text=f"X={xl}", font=("Helvetica",11,"bold"),
                     fg=WHITE, bg=hbg, width=8, relief="flat",
                     padx=4, pady=6).grid(row=0, column=ci+1, sticky="nsew",
                                           padx=1, pady=1)
        # Data rows
        for ri, yl in enumerate(Y_LABELS):
            # Row label (Y value)
            tk.Label(parent, text=f"Y={yl}", font=("Helvetica",11,"bold"),
                     fg=WHITE, bg=rhbg, width=8, relief="flat",
                     padx=4, pady=5).grid(row=ri+1, column=0, sticky="nsew",
                                           padx=1, pady=1)
            for ci in range(len(X_VALS)):
                v   = zvars[ri][ci]      # the StringVar for this cell
                bg2 = bgfn(v.get())      # background colour based on current value
                fg2 = fgfn(v.get())      # foreground colour based on current value
                if edit:
                    # Entry: user can type a new value
                    e = tk.Entry(parent, textvariable=v,
                                 font=("Helvetica",11,"bold"),
                                 bg=bg2, fg=fg2, relief="flat",
                                 justify="center", width=8)
                    e.grid(row=ri+1, column=ci+1, sticky="nsew", padx=1, pady=1)
                else:
                    # Label: displays the StringVar value, updates automatically
                    tk.Label(parent, textvariable=v,
                             font=("Helvetica",11,"bold"),
                             bg=bg2, fg=fg2, relief="flat",
                             justify="center", width=8, padx=4,
                             pady=5).grid(row=ri+1, column=ci+1,
                                          sticky="nsew", padx=1, pady=1)

    def _refresh_results(self):
        """Destroy and rebuild the results grid with the latest pad_z_vars values."""
        for w in self._results_parent.winfo_children():
            w.destroy()   # remove all existing child widgets
        self._build_grid(self._results_parent, self.pad_z_vars,
                         pad_cell_bg, pad_cell_fg, PAD_COL, PAD_COL2, edit=False)

    def _get_z_data(self):
        """
        Read the 6×7 horse-back Z grid from the GUI entry fields.
        Returns a plain list[list[float]] — what inflate_saddle_pad() expects.
        Cells with invalid content (empty, non-numeric) default to 0.0.
        """
        out = []
        for ri in range(len(Y_VALS)):
            row = []
            for ci in range(len(X_VALS)):
                try:
                    row.append(float(self.z_vars[ri][ci].get()))
                except ValueError:
                    row.append(0.0)   # fallback for non-numeric input
            out.append(row)
        return out

    def _load_csv(self):
        """
        Open a file dialog, read a horse_measure.py CSV, and update the Z grid.
        Only Z values whose X,Y match known grid positions are imported.
        """
        path = filedialog.askopenfilename(
            filetypes=[("CSV","*.csv"), ("All","*.*")],
            title="Load horse_measure CSV")
        if not path: return   # user cancelled the dialog

        try:
            loaded = skipped = 0
            with open(path, newline="") as f:
                for row in csv.DictReader(f):   # DictReader uses first row as keys
                    try:
                        xv = float(row["X"])
                        yv = float(row["Y"])
                        zv = float(row["Z"])
                    except (KeyError, ValueError):
                        skipped += 1; continue

                    # Find which grid cell this (X,Y) belongs to
                    found = False
                    for ci, x in enumerate(X_VALS):
                        if abs(xv - x) < 1.0:   # within 1mm tolerance
                            for ri, y in enumerate(Y_VALS):
                                if abs(yv - y) < 1.0:
                                    self.z_vars[ri][ci].set(str(round(zv, 2)))
                                    loaded += 1; found = True; break
                        if found: break
                    if not found: skipped += 1

            msg = f"Loaded {loaded} Z values."
            if skipped: msg += f"  ({skipped} skipped)"
            self._set_status(msg)

            # Auto-fill horse name from the filename if field is empty
            if not self.horse_name_var.get().strip():
                self.horse_name_var.set(
                    os.path.splitext(os.path.basename(path))[0].replace("_"," "))
            messagebox.showinfo("Loaded", msg)
        except Exception as ex:
            messagebox.showerror("Load Error", str(ex))

    def _reset_z(self):
        """Reset all Z values to the formula defaults after confirming with the user."""
        if messagebox.askyesno("Reset", "Reset Z values to formula defaults?"):
            for ri in range(len(Y_VALS)):
                for ci in range(len(X_VALS)):
                    self.z_vars[ri][ci].set(str(DEFAULT_Z[ri][ci]))
            self._set_status("Reset to defaults.")

    def _compute(self):
        """
        Read parameters, run inflate_saddle_pad() in a background thread,
        then update the Results tab with the computed Z_top values.

        WHY THREADING?
          inflate_saddle_pad() and the spline fitting can take 1–2 seconds.
          Running on the main thread would freeze the window during that time.
          We use threading.Thread(target=run, daemon=True).start() to run
          the slow computation in the background.

          daemon=True means the thread is automatically killed when the main
          program exits — prevents "zombie" threads keeping the program alive.

          self.after(0, function) safely schedules a GUI update on the main
          thread.  tkinter is not thread-safe, so we never touch widgets
          directly from a background thread.
        """
        try:
            t  = float(self.thickness_var.get())
            cr = float(self.corner_radius_var.get())
            fi = float(self.fillet_var.get())
            if t <= 0: raise ValueError("Thickness must be positive.")
        except ValueError as ex:
            messagebox.showerror("Parameter Error", str(ex)); return

        self._set_status("Computing…")
        self.config(cursor="watch")   # show hourglass cursor
        self.update()                  # force window refresh before thread starts

        Z = self._get_z_data()   # snapshot of the Z grid (thread reads this)

        def run():
            """Background computation — no GUI calls here (not thread-safe)."""
            try:
                geo = inflate_saddle_pad(Z, t, cr, fi)
                self._geo = geo   # store for later use by other buttons

                # Update the results grid StringVars
                for ri in range(len(Y_VALS)):
                    for ci in range(len(X_VALS)):
                        self.pad_z_vars[ri][ci].set(str(geo["pad_Z_table"][ri][ci]))

                # Schedule GUI updates on the main thread
                self.after(0, self._refresh_results)

                # Compute info string for the results banner
                fh = [Z[r][c] for r in range(len(Y_VALS)) for c in range(len(X_VALS))]
                fp = [geo["pad_Z_table"][r][c]
                      for r in range(len(Y_VALS)) for c in range(len(X_VALS))]
                z_offsets = [float(p) - float(h) for p, h in zip(fp, fh)]
                mz   = sum(z_offsets) / len(z_offsets)
                zmin = min(z_offsets)
                zmax = max(z_offsets)
                # Mean Nz = mean Z-component of the unit normal
                mean_nz = float(geo["Nz"].mean())
                # Explanation note: Z offset < thickness is CORRECT for a concave surface.
                # The horse back drops away laterally, so the normal vectors lean
                # outward. The Z-component of a 20mm normal is 20*Nz < 20mm.
                # The TRUE 3D distance between bottom and top is always exactly
                # thickness_mm (verified: |P_top - P_bottom| = t at every point).
                info = (f"Computed ✓   Nominal thickness: {t:.1f} mm   "
                        f"Z offset range: {zmin:.2f}–{zmax:.2f} mm   "
                        f"Mean Z offset: {mz:.2f} mm  "
                        f"(= {t:.0f} mm × mean cos(slope) = {t:.0f}×{mean_nz:.4f})   "
                        f"True 3D thickness = exactly {t:.1f} mm at all 42 points")
                self.after(0, lambda: self.results_info.set(info))
                self.after(0, lambda: self.nb.select(3))   # switch to Results tab
                self.after(0, lambda: self._set_status(f"Done. Thickness {t:.1f} mm."))
            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("Compute Error", str(ex)))
                self.after(0, lambda: self._set_status("Failed."))
            finally:
                # always restore the cursor, even if an error occurred
                self.after(0, lambda: self.config(cursor=""))

        threading.Thread(target=run, daemon=True).start()

    def _preview(self):
        """
        Generate Charts 3, 4, 5 (cross-sections, contour, thickness) as static
        PNGs and show them in a scrollable image window.

        Charts 1 and 2 (the 3D views) are available via 🐴 Interactive 3-D.
        Static chart images are also included in the PDF report.

        Temp PNG files are cleaned up when the preview window closes.
        """
        if not self._geo:
            messagebox.showinfo("Not computed", "Click ⚡ Compute first."); return

        self._set_status("Generating 2-D charts…")
        self.config(cursor="watch"); self.update()
        geo = self._geo; hn = self.horse_name_var.get().strip()

        def run():
            """Background thread: generate the three 2D chart PNGs."""
            try:
                p3 = chart_cross_sections(geo, hn)
                p4 = chart_top_contour(geo, hn)
                p5 = chart_thickness_map(geo, hn)
                static_paths  = [p3, p4, p5]
                static_titles = [
                    "Chart 3 — Cross-Section Profiles",
                    "Chart 4 — Pad Top Contour (Bird's Eye)",
                    "Chart 5 — Thickness Map",
                ]

                def show():
                    """Open the preview window (runs on main thread via self.after)."""
                    win = tk.Toplevel(self)
                    win.title("2-D Charts Preview")
                    win.configure(bg=BG)

                    # Information banner directing to Interactive 3D for 3D views
                    info = tk.Frame(win, bg=LT_BLUE, padx=12, pady=8)
                    info.pack(fill="x")
                    tk.Label(info,
                             text="3-D rotatable charts (Analytical + Realistic Felt)"
                                  " → click  🐴 Interactive 3-D",
                             font=("Helvetica",11,"bold"), fg=NAVY, bg=LT_BLUE).pack()

                    sf = ScrollableFrame(win, bg=BG); sf.pack(fill="both", expand=True)

                    for p, ti in zip(static_paths, static_titles):
                        tk.Label(sf.inner, text=ti, font=("Helvetica",12,"bold"),
                                 fg=NAVY, bg=BG).pack(pady=(10,2))
                        if PIL_AVAILABLE:
                            try:
                                # Open PNG, resize to fit the window, convert for tkinter
                                img = PILImage.open(p)
                                img.thumbnail((860, 560), PILImage.LANCZOS)
                                ph  = ImageTk.PhotoImage(img)
                                lb  = tk.Label(sf.inner, image=ph, bg=BG)
                                lb.image = ph   # keep reference to prevent garbage collection
                                lb.pack(pady=2)
                            except Exception:
                                tk.Label(sf.inner, text=f"saved: {p}",
                                         fg=STEEL, bg=BG).pack()
                        else:
                            # Pillow not installed — just show the file path
                            tk.Label(sf.inner, text=f"saved: {p}",
                                     fg=STEEL, bg=BG).pack()

                    win.geometry("920x720")

                    # Clean up temp PNG files when the preview window is closed
                    def _cleanup(_paths=list(static_paths)):
                        for _p in _paths:
                            try: os.remove(_p)
                            except OSError: pass
                    win.bind("<Destroy>", lambda e: _cleanup())

                self.after(0, show)
                self.after(0, lambda: self._set_status(
                    "2-D charts ready.  For rotatable 3-D → click 🐴 Interactive 3-D."))
            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("Chart error", str(ex)))
            finally:
                self.after(0, lambda: self.config(cursor=""))

        threading.Thread(target=run, daemon=True).start()

    def _interactive(self):
        """Open the live two-panel rotatable 3D window."""
        if not self._geo:
            messagebox.showinfo("Not computed", "Click ⚡ Compute first."); return
        open_interactive_3d(self._geo, self.horse_name_var.get().strip())

    def _save_pdf(self):
        """
        Ask the user where to save the PDF, then generate all 5 charts and
        build the PDF report in a background thread.
        Temp chart PNGs are deleted after the PDF is written.
        """
        if not self._geo:
            messagebox.showinfo("Not computed", "Click ⚡ Compute first."); return

        hn   = self.horse_name_var.get().strip()
        safe = "".join(c for c in hn if c.isalnum() or c in " _-").strip()
        fn   = f"{safe}_saddle_pad_report.pdf" if safe else "saddle_pad_report.pdf"

        out = filedialog.asksaveasfilename(
            defaultextension=".pdf", filetypes=[("PDF","*.pdf")],
            initialfile=fn, title="Save PDF")
        if not out: return   # user cancelled

        self._set_status("Generating PDF…")
        self.config(cursor="watch"); self.update()
        Z  = self._get_z_data()
        geo = self._geo
        cd  = self.calc_date_var.get().strip()

        def run():
            try:
                paths = generate_all_charts(geo, hn)   # all 5 charts → temp PNGs
                build_pdf(Z, geo, paths, out, horse_name=hn, calc_date=cd)
                # Clean up temp chart files
                for p in paths:
                    try: os.remove(p)
                    except: pass
                self.after(0, lambda: self._set_status(
                    f"PDF saved: {os.path.basename(out)}"))
                self.after(0, lambda: messagebox.showinfo("Saved", f"PDF saved:\n{out}"))
                # Open the PDF automatically (Windows only; silently fails elsewhere)
                try: os.startfile(out)
                except: pass
            except Exception as ex:
                self.after(0, lambda: messagebox.showerror("PDF error", str(ex)))
            finally:
                self.after(0, lambda: self.config(cursor=""))

        threading.Thread(target=run, daemon=True).start()

    def _save_csv(self):
        """Ask where to save the CSV, then write it (runs synchronously — fast)."""
        if not self._geo:
            messagebox.showinfo("Not computed", "Click ⚡ Compute first."); return

        hn   = self.horse_name_var.get().strip()
        safe = "".join(c for c in hn if c.isalnum() or c in " _-").strip()
        fn   = f"{safe}_saddle_pad_coords.csv" if safe else "saddle_pad_coords.csv"

        out = filedialog.asksaveasfilename(
            defaultextension=".csv", filetypes=[("CSV","*.csv")],
            initialfile=fn, title="Save CSV")
        if not out: return

        try:
            save_pad_csv(self._get_z_data(), self._geo, out,
                         horse_name=hn,
                         calc_date=self.calc_date_var.get().strip())
            self._set_status(f"CSV saved: {os.path.basename(out)}")
            messagebox.showinfo("Saved",
                f"Coordinates saved:\n{out}\n\n"
                "Columns: X, Y, Z_bottom, Z_top, Z_offset, Nx, Ny, Nz\n"
                "42 rows  (6 Y positions × 7 X positions)")
            try: os.startfile(out)
            except: pass
        except Exception as ex:
            messagebox.showerror("CSV error", str(ex))

    def _center_window(self):
        """
        Calculate the screen size and position the window at the centre.
        update_idletasks() forces tkinter to process all pending layout events
        so winfo_reqwidth/height return accurate values.
        """
        self.update_idletasks()
        w  = self.winfo_reqwidth()    # required width of the window content
        h  = self.winfo_reqheight()   # required height
        sw = self.winfo_screenwidth()  # screen width in pixels
        sh = self.winfo_screenheight() # screen height in pixels
        # Move window so its centre matches the screen centre
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

if __name__ == "__main__":
    app = SaddlePadApp()
    app.mainloop()
