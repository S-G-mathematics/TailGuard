# TailGuard Environment & Research Reproducibility Guide

This guide documents the intended benchmark reproduction workflow, software dependencies, and saved artifacts. The commands have not been rerun as part of this documentation review.

---

## 1. Environment & Prerequisites

- **Operating System**: Linux (Ubuntu 22.04/24.04 LTS), macOS 13+, or Windows 10/11.
- **Python Runtime**: Python 3.10, 3.11, or 3.12 (Tested on Python 3.14).
- **LaTeX Compiler (Optional for PDF paper)**: MiKTeX or TeX Live with `pdflatex` and `bibtex`.

---

## 2. Dependencies Setup

```bash
# 1. Clone repository
git clone https://github.com/S-G-mathematics/TailGuard.git
cd TailGuard

# 2. Create isolated virtual environment
python -m venv venv

# Activate on Windows:
venv\Scripts\activate

# Activate on Linux/macOS:
source venv/bin/activate

# 3. Install required packages
pip install simpy networkx numpy pandas matplotlib pytest
```

### Dependency versions recorded in the project documentation
- `simpy>=4.1.0` (Discrete event engine)
- `networkx>=3.0` (Graph topology modeler)
- `numpy>=1.24.0` (Stochastic distributions & matrix stats)
- `pandas>=2.0.0` (Telemetry export & analysis)
- `matplotlib>=3.7.0` (Publication plot generation)
- `pytest>=8.0.0` (Unit test framework)

---

## 3. Single-Command Full Experiment Reproduction

To execute all 7 benchmark scenarios over 20 random seeds, run feature ablation studies, and auto-generate all publication plots and LaTeX tables:

```bash
python -m distributed_scheduler.experiments.run_all
```

---

## 4. Expected Output Artifacts

Upon completion, the following directories will be updated:

1. **`results/summary_metrics.json`**: Telemetry JSON metrics reporting mean $\pm$ standard deviation ($\mu \pm \sigma$) across 20 seeds.
2. **`results/ablation_study.csv`**: CSV table quantifying feature ablation performance.
3. **`plots/`**: High-resolution PNG plots:
   - `average_latency_comparison.png`
   - `tail_latency_p95_p99.png`
   - `latency_cdf_curves.png`
   - `throughput_comparison.png`
   - `deadline_miss_rate.png`
4. **`paper/metrics_table.tex`**: Auto-generated LaTeX performance table.
5. **`results/interactive_report.html`**: Standalone dark-mode HTML research report dashboard.

---

## 5. Running Pytest Verification Suite

To verify core simulator components (Process lifecycle, RAM allocation, MLFQ queues, Network propagation):

```bash
python -m pytest -v
```

---

## 6. Compiling LaTeX Research Preprint

To re-compile the IEEE research paper PDF with auto-generated tables and figures:

```bash
cd paper
pdflatex -interaction=nonstopmode latency_aware_scheduling.tex
bibtex latency_aware_scheduling
pdflatex -interaction=nonstopmode latency_aware_scheduling.tex
```

---

## 7. Deterministic Random Seeds

All stochastic workload generators use fixed random seeds (`seed=1...20`) via `np.random.RandomState` to support repeatable comparisons. Exact cross-platform numerical equivalence has not been independently established; record the Python and dependency versions used for each run.
