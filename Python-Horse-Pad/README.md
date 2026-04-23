# Python-Horse-Pad — Custom Saddle Pad Designer

**Program:** `saddle_pad.py` v5  
**Language:** Python 3.10+  
**Platform:** Windows · macOS · Linux

---

## ⚡ Install Required Libraries — Do This First

Before running the program, install the required libraries. Open a command prompt or terminal and paste the line for your platform:

**Windows:**
```
pip install matplotlib numpy scipy reportlab Pillow
```

**macOS / Linux:**
```
pip3 install matplotlib numpy scipy reportlab Pillow
```

> Requires **Python 3.10 or later** — download from [python.org/downloads](https://www.python.org/downloads/).  
> On Windows, check **"Add Python to PATH"** during installation.  
> Already installed Python-Horse-Measure? Just add `scipy`: `pip install scipy` (Windows) or `pip3 install scipy` (macOS/Linux).

---

## What This Tool Does

Takes the 42 XYZ measurements of a horse's back (from `Python-Horse-Measure`, or loaded from a CSV) and computes the exact 3-D geometry of a custom saddle pad that perfectly fits that horse. The pad is inflated outward from the measured surface using true geometric normals, ensuring uniform thickness at every point regardless of surface curvature. Produces five professional charts and exports both a PDF report and a CSV data file.

---

## Files in This Folder

| File | Description |
|------|-------------|
| `saddle_pad.py` | Main application — run this file |
| `Launch_Python_Pad_Program.png` | Screenshot: launching this program from the command prompt |
| `assets/horse_axes.png` | Coordinate system reference diagram (must be in the same folder as the .py file when running) |
| `docs/saddle_pad_setup_guide.docx` | Platform-specific setup guide for Windows, macOS, and Linux |
| `sample_data/` | Place your saved `.csv` data exports here |

---

## Library Reference

| Library | Required? | Purpose |
|---------|-----------|---------|
| `matplotlib` | ✅ Required | All five charts and 3-D rendering |
| `numpy` | ✅ Required | Surface grid calculations and normal vectors |
| `scipy` | ✅ Required | Bicubic spline interpolation for accurate Z_top values |
| `reportlab` | ✅ Required | PDF report generation |
| `Pillow` | ☑ Recommended | In-app chart preview images |
| `tkinter` | Bundled | GUI framework — included with Python, no install needed |

To verify everything installed correctly:
```
python -c "import matplotlib, numpy, scipy, reportlab, PIL; print('All OK')"
```

---

## How to Run

### Step 1 — Open a command prompt or terminal

**Windows:** Press the Windows key, type `cmd`, press Enter.  
**macOS:** Press `Cmd + Space`, type `Terminal`, press Enter.  
**Linux:** Press `Ctrl + Alt + T` (or open your terminal app).

### Step 2 — Navigate to the Python-Horse-Pad folder

**Windows:**
```
cd C:\Users\YourName\Documents\equine-measurements\Python-Horse-Pad
```

**macOS / Linux:**
```
cd ~/Documents/equine-measurements/Python-Horse-Pad
```

> **Tip:** You can drag the folder from your file manager into the terminal window after typing `cd ` to paste the full path.

### Step 3 — Launch the program

**Windows:**
```
python saddle_pad.py
```

**macOS / Linux:**
```
python3 saddle_pad.py
```

See `Launch_Python_Pad_Program.png` in this folder for a screenshot of this process.

---

## Application Tabs

| Tab | Purpose |
|-----|---------|
| 📋 Instructions | Geometry explanation and step-by-step workflow |
| 🐴 Horse Data | Editable 6 × 7 Z grid; Load CSV from `horse_measure.py`; Reset to defaults |
| ⚙️ Parameters | Thickness (mm), Corner Radius (mm), Edge Fillet (mm) |
| 📐 Results | Computed Z_top table; geometry note; statistics banner |
| 🐴 Orientation | Coordinate system reference diagram |

---

## Toolbar Buttons

| Button | Action |
|--------|--------|
| ⚡ Compute | Run the inflation calculation; switch to Results tab |
| 🔄 2-D Charts | Generate Charts 3, 4, 5 as static images in a scrollable window |
| 🐴 Interactive 3-D | Open live two-panel rotatable window (Charts 1 and 2) |
| 💾 Save PDF | Generate all 5 charts and build the full PDF report |
| 📊 Save CSV | Export X, Y, Z_bottom, Z_top, Z_offset, Nx, Ny, Nz for all 42 points |

---

## Workflow

```
1. Load Data    →  Use defaults, or load a CSV from Python-Horse-Measure
2. Set Params   →  Adjust thickness, corner radius, edge fillet as needed
3. Compute      →  Click ⚡ Compute
4. View Results →  Check the Results tab; click 🐴 Interactive 3-D to rotate the pad
5. Export       →  💾 Save PDF  and/or  📊 Save CSV
```

---

## Five Charts

| # | Name | What it shows |
|---|------|---------------|
| 1 | Analytical 3-D | Horse-back heatmap + grey-green felt top surface + 42 orange normal vectors |
| 2 | Realistic Felt | Two-panel: standard view (left) + withers-end view showing front-to-back rocker (right) |
| 3 | Cross-Section Profiles | Six lateral profiles, one per Y row; dashed = horse back, solid = pad top, shaded = pad material |
| 4 | Pad Top Contour | Bird's-eye filled contour map of Z_top values |
| 5 | Thickness Map | Colour map showing edge fillet and corner taper zones |

---

## The Geometry (How the Pad is Computed)

The fundamental calculation is **true 3-D normal inflation**:

```
N̂ = normalise(-∂z/∂x,  -∂z/∂y,  1)      ← unit normal at each point
P_top = P_bottom + thickness × N̂          ← inflate along the normal
```

On a curved surface, the surface normal leans away from vertical. The vertical height gained (`Z_offset = Z_top − Z_bottom`) is slightly less than `thickness` at the sloped sides of the back — but the true 3-D perpendicular thickness is always exactly `thickness`. This is geometrically correct.

---

## Coordinate System

| Axis | Direction | Origin |
|------|-----------|--------|
| X | Lateral: −X = left of rider, +X = right | Dorsal midline (spine) |
| Y | Longitudinal: Y = 0 at withers, −Y toward tail | ~50 mm behind withers |
| Z | Vertical: +Z = up toward sky | Reference level |

Grid: 7 X positions (−150, −100, −50, 0, +50, +100, +150 mm) × 6 Y positions (0, −100, −200, −300, −400, −500 mm) = **42 points total**

---

## CSV Export Format

| Column | Description |
|--------|-------------|
| X | Lateral position (mm) |
| Y | Longitudinal position (mm) |
| Z_bottom | Horse-back height — pad inner surface (mm) |
| Z_top | Pad outer surface height at vertical ray intersection (mm) |
| Z_offset | Z_top − Z_bottom (mm) |
| Nx | X component of unit surface normal |
| Ny | Y component of unit surface normal |
| Nz | Z component of unit surface normal (= cos of surface slope) |

---

## Version History

| Version | Changes |
|---------|---------|
| v5 | Comprehensive educational comments; SCIPY_OK guards on all interpolation functions; bilinear fallback; temp file cleanup; CSV uses Field/Value metadata rows; unused variables removed |
| v4 | True 3-D normal inflation geometry; solid surfaces on regular fine grid; all 42 normal vectors in Chart 1; withers-end rocker view in Chart 2; Interactive 3-D two-panel window |
| v3 | Vertical-ray Z_top intersection; Z_top > Z_bottom guaranteed at all 42 points |
| v2 | 3-D normal inflation geometry; bicubic spline upsampling; PDF and CSV export |
| v1 | Initial data entry grid, basic 3-D surface render |
