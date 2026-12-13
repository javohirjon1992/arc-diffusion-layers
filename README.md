# ARK diffusion layer tests

Run the mathematical checks and CPU benchmarks for *ARK: A Parameterized Family of Rotation–XOR Diffusion Layers With Provable Branch Number Bounds and Performance Evaluation*.

This repository contains the test software and input parameters for 21 ARK configurations. It produces numerical results on your computer. It includes no manuscript, plots or previous measurements.

## Quick start on Windows x64

1. Extract the entire project to a short, writable folder such as `C:\ARK`. Keep the folder structure intact.
2. Open `TEST.cmd` to install the local tools and run a four-stage smoke test. The first launch needs internet access to GitHub and PyPI.
3. Once the quick test finishes, close other CPU-intensive applications and open `RUN_ALL.cmd` for the complete experiment.
4. Open `runs` to find the timestamped output directory and ZIP archive.

To use the interactive menu instead, open `START.cmd`. It launches the desktop application or falls back to a console menu when Tk is unavailable.

## Environment

The Windows launcher downloads Python 3.12 x64 and WinLibs GCC into the project-local `.runtime` directory. It installs NumPy and psutil using the versions in [requirements.txt](requirements.txt). You do not need to install Python or GCC globally. Compiler and runtime builds can vary between installations.

## Test modes

| Command | Work performed | Archive suffix |
| --- | --- | --- |
| `TEST.cmd` | Basic checks, C implementation audit, dependent-call timing and stream throughput | `_TEST_ONLY.zip` |
| `RUN_ALL.cmd` | All 16 stages, including branch numbers, matrix properties, support analysis, layouts, avalanche measurements, comparisons and CPU benchmarks | `_COMPLETE.zip` |

A completed run means all selected stages finished successfully. The program does not compare your results against an archived dataset. Timings depend on hardware, compiler settings and system load.

## Output files

Each run creates a separate directory under `runs/`. File availability depends on the selected mode.

| Path | Contents |
| --- | --- |
| `machine.json` | CPU, memory, OS, compiler and Python environment. Additional Windows hardware information is recorded when available. |
| `durations_seconds.json` | Elapsed time for each completed stage |
| `data/` | Input parameters and generated results in JSON, NumPy or TSV format |
| `log.txt` | Stage output and diagnostics |

Results stay on your computer. Review logs and machine details before sharing an archive. The historical MRK identifiers in source files and data keys are retained for compatibility.

## Troubleshooting

- **Setup failure** — Check `setup.log` and `.runtime/pip.log`. Confirm that the folder is writable and that GitHub and PyPI are reachable.
- **GCC linker error** — Extract a fresh copy to a short path without spaces or non-ASCII characters. Run `TEST.cmd` there to install a new local runtime.
- **Experiment failure** — Inspect `ERROR.txt` and `log.txt` in the run directory or the `_FAILED.zip` archive if created. Rerun the test after addressing the error.

## Source layout

- [lab.py](lab.py) orchestrates the test stages and packages results.
- [launch.ps1](launch.ps1) prepares the local Windows environment.
- [inputs](inputs/) contains the parameter sets and C benchmark sources.
- [reproduce](reproduce/) contains the numerical experiments and supporting algorithms.
