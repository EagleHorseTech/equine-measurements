# Python-Horse-Measure — Back Surface Measurement Tool

**Program:** `horse_measure.py` v5  
**Language:** Python 3.10+  
**Platform:** Windows · macOS · Linux

---

## ⚡ Install Required Libraries — Do This First

Before running the program, install the required libraries. Open a command prompt or terminal and paste the line for your platform:

**Windows:**
```
pip install matplotlib numpy reportlab Pillow
```

**macOS / Linux:**
```
pip3 install matplotlib numpy reportlab Pillow
```

> Requires **Python 3.10 or later** — download from [python.org/downloads](https://www.python.org/downloads/).  
> On Windows, check **"Add Python to PATH"** during installation.

---

## What This Tool Does

Records the 3-D shape of a horse's back across a 6 × 7 grid of measurement points (42 points total), generates four professional charts, and exports a PDF report. Includes a live rotatable 3-D view and a printable measurement diagram.

---

## Files in This Folder

| File | Description |
|------|-------------|
| `horse_measure.py` | Main application — run this file |
| `assets/horse_axes.png` | Coordinate system reference diagram (must be in the same folder as the .py file when running) |
| `docs/horse_measure_setup_guide.docx` | Platform-specific setup guide for Windows, macOS, and Linux |
| `sample_data/` | Place your saved `.json` session files and `.csv` data exports here |

---

## Library Reference

| Library | Purpose |
|---------|---------|
| `matplotlib` | All four charts and 3-D surface visualisation |
| `numpy` | Surface grid calculations |
| `reportlab` | PDF report generation |
| `Pillow` | In-app chart preview images |
| `tkinter` | GUI framework — bundled with Python, no install needed |

> **Note:** `scipy` is not required for this tool — only for `Python-Horse-Pad/saddle_pad.py`.

To verify everything installed correctly:
```
python -c "import matplotlib, numpy, reportlab, PIL; print('All OK')"
```

---

## How to Run

### Step 1 — Open a command prompt or terminal

**Windows:** Press the Windows key, type `cmd`, press Enter.  
**macOS:** Press `Cmd + Space`, type `Terminal`, press Enter.  
**Linux:** Press `Ctrl + Alt + T` (or open your terminal app).

### Step 2 — Navigate to the Python-Horse-Measure folder

**Windows:**
```
cd C:\Users\YourName\Documents\equine-measurements\Python-Horse-Measure
```

**macOS / Linux:**
```
cd ~/Documents/equine-measurements/Python-Horse-Measure
```

> **Tip:** You can drag the folder from your file manager into the terminal window after typing `cd ` to paste the full path.

### Step 3 — Launch the program

**Windows:**
```
python horse_measure.py
```

**macOS / Linux:**
```
python3 horse_measure.py
```

See the root-level `Launch_Python_Program.png` screenshot for a visual walkthrough of this process.

---

## Application Tabs

| Tab | Purpose |
|-----|---------|
| 📋 Instructions | Overview of the measurement workflow |
| 📐 Measurement Guide | Overhead diagram showing where to place the measurement tool |
| 🐴 Data Entry | Editable 6 × 7 Z grid — type your measurements here |
| 📊 Charts | Four generated charts |
| 🐴 Orientation | Coordinate system reference diagram |

---

## Toolbar Buttons

| Button | Action |
|--------|--------|
| 🐴 Interactive 3-D | Open live rotatable 3-D surface window |
| 💾 Save PDF | Generate all four charts and export a full PDF report |
| 📊 Save CSV | Export X, Y, Z for all 42 points as a CSV file |
| 📂 Load CSV | Reload a previously saved CSV session |
| 💾 Save Session | Save all current data as a `.json` file |
| 📂 Load Session | Reload a `.json` session file |

---

## Coordinate System

| Axis | Direction | Origin |
|------|-----------|--------|
| X | Lateral: −X = left of rider, +X = right | Dorsal midline (spine) |
| Y | Longitudinal: Y = 0 at withers, −Y toward tail | ~50 mm behind withers |
| Z | Vertical: +Z = up toward sky | Reference level |

Grid: 7 X positions × 6 Y positions = **42 points total**

---

## CSV Export Format

The exported CSV contains one row per grid point (42 rows):

| Column | Description |
|--------|-------------|
| X | Lateral position (mm) |
| Y | Longitudinal position (mm) |
| Z | Measured height (mm) |

This CSV can be loaded directly into `Python-Horse-Pad/saddle_pad.py` using its **📂 Load CSV** button, and the Z values can also be pasted into the `Excel-Spreadsheets` workbooks.

---

## Version History

| Version | Changes |
|---------|---------|
| v5 | Comprehensive educational comments; Instructions tab updated; Measurement Guide promoted to dedicated tab; code review — duplicate methods removed, bare excepts fixed, unused imports removed |
| v4 | Interactive 3-D window; Reduce/Restore Data; Save/Load CSV; Save/Load Session |
| v3 | Measurement Guide tab with overhead diagram |
| v2 | PDF report with four charts |
| v1 | Initial data entry grid and basic charting |
