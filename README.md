# 🐎 Equine Measurements — Saddle Fitting Toolkit

**Tools to assist in the saddle fitting process — measuring and visualising the 3-D shape of a horse's back, designing a custom saddle pad, and recording measurements with structured Excel templates.**

This repository contains three self-contained tools, each with its own documentation, sample data, and setup guide.

---

## What's in This Repository

| Folder | Tool | Type | Description |
|--------|------|------|-------------|
| [`Excel-Spreadsheets`](Excel-Spreadsheets/) | Saddle 3-D Master Templates | Excel (.xlsx) | Data-entry workbooks for recording and visualising 3-D back measurements |
| [`Python-Horse-Measure`](Python-Horse-Measure/) | Horse Measure | Python app | Records the 3-D shape of a horse's back; generates charts and PDF report |
| [`Python-Horse-Pad`](Python-Horse-Pad/) | Saddle Pad Designer | Python app | Designs a custom saddle pad that fits the measured surface |

---

## Project Overview

Fitting a saddle well requires understanding the exact 3-D contours of the horse's back. This project provides interactive Python tools and Excel templates that let you:

- Record measurements at a grid of points across the horse's back
- Visualise the resulting surface in multiple ways (2-D charts, live rotatable 3-D)
- Compute the geometry of a custom saddle pad that perfectly fits those contours
- Record and transform measurements for further analysis

All tools run on **Windows, macOS, and Linux** from simple desktop applications and workbooks.

The Python code is written as a **step-by-step learning resource**: every section is commented in plain language so that a reader seeing it for the first time can understand not just *what* the code does, but *why* each technique was chosen.

---

## Repository Structure

```
equine-measurements/
│
├── README.md                                  ← You are here
├── .gitignore                                 ← Keeps the repo clean
├── Launch_Python_Program.png                  ← Screenshot: how to launch a Python program
│
├── Excel-Spreadsheets/                        ← Excel measurement templates
│   ├── README.md
│   ├── Saddle_3D_MASTER.xlsx                  ← Data-entry workbook (no chart)
│   ├── Saddle_3D_MASTER_Chart.xlsx            ← Data + live 3-D surface chart
│   ├── Excel-Horse.png                        ← Screenshot: Horse sheet
│   ├── Excel-Horse-Pad.png                    ← Screenshot: Pad sheet
│   ├── assets/
│   │   └── horse_axes.png                     ← Coordinate system reference
│   ├── docs/
│   │   └── saddle_3d_setup_guide.docx         ← Full setup and usage guide
│   └── sample_data/                           ← Place your horse-specific copies here
│
├── Python-Horse-Measure/                      ← Back surface measurement app
│   ├── README.md
│   ├── horse_measure.py                       ← Main application — run this
│   ├── assets/
│   │   └── horse_axes.png                     ← Coordinate system reference
│   ├── docs/
│   │   └── horse_measure_setup_guide.docx     ← Platform setup guide
│   └── sample_data/                           ← Place your .json/.csv files here
│
├── Python-Horse-Pad/                          ← Custom saddle pad designer app
│   ├── README.md
│   ├── saddle_pad.py                          ← Main application — run this
│   ├── Launch_Python_Pad_Program.png          ← Screenshot: launching the pad program
│   ├── assets/
│   │   └── horse_axes.png                     ← Coordinate system reference
│   ├── docs/
│   │   └── saddle_pad_setup_guide.docx        ← Platform setup guide
│   └── sample_data/                           ← Place your .csv data exports here
│
└── docs/                                      ← Project-wide documentation
    └── README.md
```

---

## Quick Start

### Step 1 — Install Python (first time only)

Download **Python 3.10 or later** from [python.org/downloads](https://www.python.org/downloads/).

During installation on Windows, check **"Add Python to PATH"** — this is required so you can run Python from the command prompt.

> **Already have Python?** Check your version: open a command prompt/terminal and type `python --version` (Windows) or `python3 --version` (macOS/Linux). If it shows 3.10 or higher, you're ready.

### Step 2 — Install required libraries (first time only)

Open a command prompt or terminal and run:

**Windows:**
```
pip install matplotlib numpy scipy reportlab Pillow
```

**macOS / Linux:**
```
pip3 install matplotlib numpy scipy reportlab Pillow
```

> See the [Python Setup & Requirements](#python-setup--requirements) section below for details on what each library does.

### Step 3 — Download this repository

Click the green **Code** button at the top of this GitHub page, then choose **Download ZIP**. Extract the ZIP to a folder on your computer, for example:

- Windows: `C:\Users\YourName\Documents\equine-measurements\`
- macOS/Linux: `~/Documents/equine-measurements/`

### Step 4 — Run a tool

**Python-Horse-Measure** (back surface measurement):

Open a command prompt or terminal, navigate to the `Python-Horse-Measure` folder, and run:

```
# Windows
cd C:\Users\YourName\Documents\equine-measurements\Python-Horse-Measure
python horse_measure.py

# macOS / Linux
cd ~/Documents/equine-measurements/Python-Horse-Measure
python3 horse_measure.py
```

**Python-Horse-Pad** (saddle pad designer):

```
# Windows
cd C:\Users\YourName\Documents\equine-measurements\Python-Horse-Pad
python saddle_pad.py

# macOS / Linux
cd ~/Documents/equine-measurements/Python-Horse-Pad
python3 saddle_pad.py
```

**Excel-Spreadsheets**:

Open `Excel-Spreadsheets/Saddle_3D_MASTER.xlsx` or `Saddle_3D_MASTER_Chart.xlsx` directly in Microsoft Excel or LibreOffice Calc.

> See the [How to Launch a Python Program](#how-to-launch-a-python-program) section below for a full illustrated walkthrough.

---

## How to Launch a Python Program

The screenshot below shows the process: open a command prompt, navigate to the program folder with the `cd` command, and launch with `python program_name.py`.

![Launching a Python program from the command prompt](Launch_Python_Program.png)

### Windows — Step by Step

1. Press the **Windows key**, type `cmd`, and press **Enter** to open Command Prompt.
2. Type the `cd` command to navigate to the folder containing the `.py` file. For example:
   ```
   cd C:\Users\YourName\Documents\equine-measurements\Python-Horse-Measure
   ```
3. Type the run command and press Enter:
   ```
   python horse_measure.py
   ```
   *(Replace `horse_measure.py` with `saddle_pad.py` for the pad designer.)*

### macOS — Step by Step

1. Open **Terminal** (press `Cmd + Space`, type `Terminal`, press Enter).
2. Navigate to the folder:
   ```
   cd ~/Documents/equine-measurements/Python-Horse-Measure
   ```
3. Run the program:
   ```
   python3 horse_measure.py
   ```

### Linux — Step by Step

1. Open a terminal (varies by desktop environment — often `Ctrl + Alt + T`).
2. Navigate to the folder:
   ```
   cd ~/Documents/equine-measurements/Python-Horse-Measure
   ```
3. Run the program:
   ```
   python3 horse_measure.py
   ```

> **Tip:** You can also drag the folder from your file manager into the terminal window after typing `cd ` — this pastes the full path automatically.

---

## Python Setup & Requirements

### Python Version

Both Python apps require **Python 3.10 or later**. Download from [python.org/downloads](https://www.python.org/downloads/).

### Required Libraries

Install all required libraries in one command:

**Windows:**
```
pip install matplotlib numpy scipy reportlab Pillow
```

**macOS / Linux:**
```
pip3 install matplotlib numpy scipy reportlab Pillow
```

| Library | Required by | Purpose |
|---------|-------------|---------|
| `matplotlib` | Both Python tools | All charts and 3-D surface visualisation |
| `numpy` | Both Python tools | Surface grid calculations and normal vectors |
| `scipy` | Python-Horse-Pad only | Bicubic spline interpolation for accurate Z_top values |
| `reportlab` | Both Python tools | PDF report generation |
| `Pillow` | Both Python tools | In-app chart preview images |
| `tkinter` | Both Python tools | GUI framework — **already bundled with Python**, no install needed |

> **Already installed Python-Horse-Measure?** For Python-Horse-Pad, just add `scipy`:
> ```
> pip install scipy          # Windows
> pip3 install scipy         # macOS / Linux
> ```

### Checking Your Installation

After installing, verify each library by running Python and importing it:

```
python -c "import matplotlib, numpy, scipy, reportlab, PIL; print('All OK')"
```

If you see `All OK`, you're ready to run both tools.

### Common Installation Issues

| Problem | Solution |
|---------|----------|
| `pip` not recognised | Python was not added to PATH. Reinstall Python and check "Add Python to PATH" during setup. |
| `ModuleNotFoundError: No module named 'tkinter'` | On Linux, install it separately: `sudo apt install python3-tk` |
| `pip install` succeeds but `import` fails | You may have multiple Python versions. Try `pip3 install ...` instead of `pip install ...`. |
| Permission error on macOS/Linux | Add `--user` flag: `pip3 install --user matplotlib numpy scipy reportlab Pillow` |

---

## How the Tools Work Together

```
Python-Horse-Measure  (horse_measure.py)
    └── measures 42 XYZ points across the horse's back
    └── exports  →  *_horse_measure_data.csv
                         │
                         ├──► Excel-Spreadsheets/Saddle_3D_MASTER.xlsx
                         │         (paste Z values into measurement grid)
                         │
                         ├──► Excel-Spreadsheets/Saddle_3D_MASTER_Chart.xlsx
                         │         (same, with live 3-D surface chart)
                         │
                         └──► Python-Horse-Pad  (saddle_pad.py)
                                   └── imports via 📂 Load CSV button
                                   └── designs the custom pad geometry
                                   └── exports  →  *_saddle_pad_coords.csv
```

---

## Coordinate System

All three tools share the same coordinate system:

| Axis | Direction | Origin |
|------|-----------|--------|
| X | Lateral: −X = left of rider, +X = right | Dorsal midline (spine) |
| Y | Longitudinal: Y = 0 at withers, −Y toward tail | ~50 mm behind withers |
| Z | Vertical: +Z = up toward sky | Reference level |

Measurement grid: **7 X positions × 6 Y positions = 42 points total**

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

The `horse_axes.png` diagram in each tool's `assets/` folder illustrates this visually.

---

## Dependencies Summary

| Package | Version | Purpose |
|---------|---------|---------|
| Python | 3.10+ | Runtime |
| matplotlib | latest | Charts and 3-D surface plots |
| numpy | latest | Surface grid calculations |
| scipy | latest | Bicubic spline interpolation (Pad Designer only) |
| reportlab | latest | PDF report generation |
| Pillow | latest | In-app chart preview images |
| tkinter | bundled | GUI framework — included with Python |
| Microsoft Excel / LibreOffice | any recent | Excel workbook viewer |

---

## License

This project is licensed under the **Creative Commons Attribution 4.0 International (CC BY 4.0)** license.

You are free to use, adapt, and share it for any purpose — including commercially — as long as you give appropriate credit. See the [LICENSE](LICENSE) file for full terms.

---

*Built with Python · matplotlib · NumPy · SciPy · ReportLab · tkinter · Excel*
