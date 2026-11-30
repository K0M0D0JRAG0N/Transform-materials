# Transform-materials

This repository contains the complete implementation, verification scripts, simulation results, and interactive desktop visualizer for **Direct Form II (DF-II)** and **Transposed Direct Form II (TDF-II)** digital filters.

---

## Repository Structure

```text
.../Transform-materials/
├── .../laptrinhloi/                 # Core C implementation, verification & plotting scripts
│   ├── main.c                       # CLI entry point for batch simulation
│   ├── filter.c / filter.h          # Common filter structures & utilities
│   ├── df.c / df.h                  # Direct Form II (DF-II) realization
│   ├── tf.c / tf.h                  # Transposed Direct Form II (TF-II) realization
│   ├── tf.py                        # Python reference & transform helper script
│   ├── compare_scipy.py             # Numerical validation against scipy.signal.lfilter
│   ├── plot_results.py              # Waveform and time-domain response plotting
│   └── .../Results/                 # Generated CSV logs and comparison plots
│       ├── .../Biquad/              # Biquad filter CSV outputs (coefficients, DF-II, TF-II)
│       ├── .../Higher_Order/        # Higher-order filter CSV outputs
│       └── .../Plots/               # 8 generated comparison figures (.png)
│
├── .../visualize/                   # Interactive GUI Visualizer
│   ├── visualizer.py                # Python/Tkinter GUI interfacing with the C core via ctypes
│   ├── dsp_filter.dll               # Compiled C dynamic-link library for real-time filtering
│   └── app.ico                      # Application icon
│
├── .gitignore
└── README.md
```

---

## Quick Start (Pre-built Release)

If you want to run the interactive visualizer immediately on Windows without installing Python or a C compiler:

1. Go to the **[Releases (V1.0.0)](https://github.com/K0M0D0JRAG0N/Transform-materials/releases/tag/V1.0.0)** page.
2. Download **`DSP_Filter_Visualizer.exe`** (standalone executable with `dsp_filter.dll` bundled) or **`Transform-materials-v1.0.0.zip`** (full source archive).
3. Double-click `DSP_Filter_Visualizer.exe` to launch the application.

---

## Building & Running from Source

### 1. Core C Simulation & SciPy Verification (`.../laptrinhloi/`)
Compile the C core and run the validation and plotting scripts:

```bash
cd .../laptrinhloi
gcc main.c filter.c df.c tf.c -o filter_app.exe -lm
./filter_app.exe

# Compare C output against SciPy and generate plots
python compare_scipy.py
python plot_results.py
```

### 2. Interactive Visualizer (`.../visualize/`)
Ensure `numpy`, `scipy`, and `matplotlib` are installed, then run:

```bash
cd .../visualize
python visualizer.py
```

*(Optional)* To rebuild the standalone Windows executable via PyInstaller:

```bash
cd .../visualize
python -m PyInstaller --noconfirm --onefile --windowed --icon="app.ico" --add-binary "dsp_filter.dll;." --add-data "app.ico;." --name "DSP_Filter_Visualizer" visualizer.py
```
