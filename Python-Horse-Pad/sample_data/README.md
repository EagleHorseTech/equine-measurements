# Sample Data

Place your saved Saddle Pad Designer files here:

- `*.csv` — data exports saved from the app (📊 Save CSV button)

These files are listed in `.gitignore` and will **not** be committed to GitHub automatically. If you want to share example data, rename the file to remove the `_saddle_pad_` prefix (e.g. `example_thoroughbred_pad.csv`) so it is not caught by the ignore rule.

## CSV Column Reference

| Column | Description |
|--------|-------------|
| X | Lateral position (mm) |
| Y | Longitudinal position (mm) |
| Z_bottom | Horse-back height — pad inner surface (mm) |
| Z_top | Pad outer surface height at vertical ray intersection (mm) |
| Z_offset | Z_top − Z_bottom (mm) |
| Nx | X component of unit surface normal |
| Ny | Y component of unit surface normal |
| Nz | Z component of unit surface normal |

## Linking with Python-Horse-Measure

You can import a CSV saved by `Python-Horse-Measure/horse_measure.py` directly into `saddle_pad.py` using the **📂 Load CSV** button on the Horse Data tab. The X, Y, Z columns from that export map directly onto the Z_bottom values here.
