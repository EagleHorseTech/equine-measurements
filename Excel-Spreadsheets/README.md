# Excel-Spreadsheets — 3-D Saddle Fitting Master Templates

**Format:** Microsoft Excel (.xlsx)  
**Platform:** Windows · macOS · Linux (Microsoft Excel or LibreOffice Calc)

---

## What This Tool Does

Provides two master Excel workbooks for recording and transforming a horse's 3-D back measurements for saddle fitting. Each workbook contains two sheets — **Horse** (bare back, no pad) and **Pad** (measurements taken with a saddle pad in place).

---

## Screenshots

**Horse sheet:**

![Excel Horse sheet](Excel-Horse.png)

**Pad sheet:**

![Excel Pad sheet](Excel-Horse-Pad.png)

---

## The Two Workbooks

| File | Sheets | 3-D Surface Chart | When to use |
|------|--------|-------------------|-------------|
| `Saddle_3D_MASTER.xlsx` | Horse, Pad | ✗ None | Data entry and export only — fastest to work with, smallest file |
| `Saddle_3D_MASTER_Chart.xlsx` | Horse, Pad | ✅ One per sheet | When you want a live visual of the surface shape as you type |

Both workbooks share the same measurement grid layout, the same Modified Values section, and the same default Z values. The only structural difference is the embedded 3-D chart in the Chart version.

---

## The 3-D Surface Chart (Chart Version Only)

`Saddle_3D_MASTER_Chart.xlsx` includes a **3-D Surface chart** on each sheet that updates automatically as you type:

| Sheet | Chart title | Data plotted |
|-------|-------------|--------------|
| Horse | Modified Values — Horse Data | Modified Values grid |
| Pad | Modified Values — Pad Data | Modified Values grid |

Because the chart plots the **Modified Values** grid (not the raw input grid), it updates instantly whenever you change the Add or Multiply control cells.

---

## Files in This Folder

| File | Description |
|------|-------------|
| `Saddle_3D_MASTER.xlsx` | Master template — data only, no chart |
| `Saddle_3D_MASTER_Chart.xlsx` | Master template — data + embedded 3-D surface chart on each sheet |
| `Excel-Horse.png` | Screenshot of the Horse sheet |
| `Excel-Horse-Pad.png` | Screenshot of the Pad sheet |
| `assets/horse_axes.png` | Coordinate system reference diagram |
| `docs/saddle_3d_setup_guide.docx` | Full setup and usage guide for both workbooks |
| `sample_data/` | Place your completed, horse-specific copies here |

---

## How to Use

### Step 1 — Open the workbook

Double-click `Saddle_3D_MASTER.xlsx` or `Saddle_3D_MASTER_Chart.xlsx` to open it in Microsoft Excel or LibreOffice Calc.

- Use **`Saddle_3D_MASTER.xlsx`** if you want a lightweight data-entry sheet, or plan to import values into the Python tools and visualise there.
- Use **`Saddle_3D_MASTER_Chart.xlsx`** if you want a live 3-D surface preview that updates as you type.

### Step 2 — Make a copy for your horse

> ⚠️ **Do not edit the master files directly.** Always make a copy first.

**Microsoft Excel:** File → Save As → give it a new name (e.g. `Roxy_Feb2026.xlsx`)  
**LibreOffice Calc:** File → Save a Copy

Place your horse-specific copy in the `sample_data/` folder to keep things organised.

### Step 3 — Enter measurements

Go to the **Horse** sheet (no pad) or the **Pad** sheet (with pad in place). In the measurement grid, click the cell at the correct (X, Y) intersection and type the measured Z value in millimetres.

```
         X →  -150  -100   -50     0   +50  +100  +150
Y ↓
  0   (withers)
 -100
 -200
 -300
 -400
 -500  (loin)
```

### Step 4 — Use Modified Values (optional)

Two control cells transform all 42 values simultaneously:

| Control | Default | Effect |
|---------|---------|--------|
| Add (G21) | 0 | Shifts every Z value up (positive) or down (negative) |
| Multiply (G22) | 1 | Scales every Z value — use `0.03937` for mm → inches, `25.4` for inches → mm |

The Modified Values grid and the 3-D chart (Chart version) update automatically.

---

## Coordinate System

| Axis | Direction | Origin |
|------|-----------|--------|
| X | Lateral: −X = left of rider, +X = right | Dorsal midline (spine) |
| Y | Longitudinal: Y = 0 at withers, −Y toward tail | ~50 mm behind withers |
| Z | Vertical: +Z = up toward sky | Reference level |

Grid: 7 X positions × 6 Y positions = **42 points total**

See `assets/horse_axes.png` for a visual reference.

---

## Linking with the Python Tools

Z values entered here can be imported directly into `Python-Horse-Pad/saddle_pad.py` using the **📂 Load CSV** button — export a CSV from `Python-Horse-Measure/horse_measure.py` first, or type values directly.

```
Python-Horse-Measure  →  exports CSV  →  paste Z column into this workbook
                                          OR
                                          load CSV directly into Python-Horse-Pad
```

---

## Naming Convention for Saved Copies

```
HorseName_MeasurementDate.xlsx
HorseName_MeasurementDate_Chart.xlsx
```

Examples:
- `Roxy_Feb2026.xlsx`
- `Roxy_Feb2026_Chart.xlsx`
- `Apollo_Mar2026_WithPad.xlsx`

---

## Version History

| Version | File | Changes |
|---------|------|---------|
| v1 | `Saddle_3D_MASTER.xlsx` | Initial master template — Horse and Pad sheets with measurement grid and Modified Values section |
| v1 | `Saddle_3D_MASTER_Chart.xlsx` | Same as above, plus an embedded 3-D surface chart on each sheet plotting the Modified Values grid |
