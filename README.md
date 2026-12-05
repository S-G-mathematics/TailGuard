# TailGuard — Network-Aware Distributed Scheduling

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Paper PDF](https://img.shields.io/badge/Paper-Research%20Manuscript-red.svg)](paper/latency_aware_scheduling.pdf)
[![Discrete Event Simulator](https://img.shields.io/badge/Engine-SimPy%20%2B%20NetworkX-informational.svg)](distributed_scheduler)

> A discrete-event simulator that bridges **OS-level CPU/memory scheduling** with **network-aware distributed placement** — evaluated on synthetic stress workloads *and* real Apache Spark / OpenStack production traces.

**Start here:** [Research manuscript](paper/latency_aware_scheduling.pdf) · [Reproduce experiments](REPRODUCIBILITY.md) · [Architecture](docs/architecture.md) · [Evaluation methodology](docs/experiments.md)

## Experimental highlights

| Workload / comparison | Saved result |
| --- | --- |
| Synthetic HFT, TailGuard vs round robin | p99 latency: 5.95 vs 8.01 ms |
| Synthetic HFT, TailGuard vs FCFS | Tied at the reported precision |
| Network-penalty ablation | Deadline misses: 0.1% with full policy vs 70.7% without the penalty |
| Batch and Spark workloads | Least-loaded scheduling can achieve lower mean latency |

Results cover seven simulated scenarios, four policies and 20 seeds per scenario, including replay workloads derived from Spark and OpenStack logs. These are simulation results rather than measurements from a deployed distributed scheduler.

[Raw benchmark summary](results/summary_metrics.json) · [Ablation data](results/ablation_study.csv) · [Plots](plots/)

<p align="center">
  <img src="media/tailguard_dashboard_walkthrough.gif" alt="TailGuard interactive dashboard walkthrough" width="850">
  <br>
  <em>Live walkthrough of the auto-generated interactive research dashboard (<code>results/interactive_report.html</code>)</em>
</p>

---

## Why TailGuard

Classical OS schedulers (CFS, MLFQ) see CPU and memory but are blind to the network. Distributed orchestrators see cluster load but poll at second-scale granularity. Neither answers the question that matters for latency-critical systems: *"if I place this job on a remote node right now, will the network hop cost more than the time I save?"*

TailGuard answers that with an **execution-relative scoring function** — it weighs network migration cost against a job's own expected runtime, so short jobs stay local while long-running jobs get offloaded to idle capacity.

---

## System Architecture

```
                                  Workload Stream
                     (Poisson Generator / Real Traces: Spark & OpenStack)
                                        │
                                        ▼
                          Global Distributed Scheduler
                 (FCFS / Round Robin / Least Loaded / TailGuard)
                                        │
                                        ▼
                            Network Interconnect Mesh
                  (Link Latency + Dynamic Bandwidth Queuing)
                                        │
             ┌──────────────────────────┼──────────────────────────┐
             ▼                          ▼                          ▼
      ┌─────────────┐            ┌─────────────┐            ┌─────────────┐
      │   Node 0    │            │   Node 1    │            │   Node 2    │
      │  (Mini-OS)  │            │  (Mini-OS)  │            │  (Mini-OS)  │
      │ ┌─────────┐ │            │ ┌─────────┐ │            │ ┌─────────┐ │
      │ │ RAM Mgr │ │            │ │ RAM Mgr │ │            │ │ RAM Mgr │ │
      │ └────┬────┘ │            │ └────┬────┘ │            │ └────┬────┘ │
      │      ▼      │            │      ▼      │            │      ▼      │
      │ ┌─────────┐ │            │ ┌─────────┐ │            │ ┌─────────┐ │
      │ │CPU MLFQ │ │            │ │CPU MLFQ │ │            │ │CPU MLFQ │ │
      │ └─────────┘ │            │ └─────────┘ │            │ └─────────┘ │
      └─────────────┘            └─────────────┘            └─────────────┘
```

Each simulated node runs its own **mini-OS**: a multi-level feedback queue CPU scheduler with starvation-age boosting, and a physical RAM manager that tracks live memory pressure and OOM wait queues. Jobs arrive from a Poisson generator or from replayed real-world traces, get scored against every candidate node by the active scheduling policy, then physically migrate across a `NetworkX`-modeled interconnect with propagation delay and dynamic link-bandwidth queuing.

---

## The TailGuard Scoring Function

For an arriving job $j$ with payload $c_j$, expected CPU burst $\tau_j$, and deadline $d_j$, every candidate node $n_k$ that satisfies the memory constraint is scored:

$$S(j, n_k, t) = w_1 (1 - U_k^{\text{cpu}}) + w_2 (1 - U_k^{\text{mem}}) - w_3 \left( \frac{T_{\text{net}}}{\max(10^{-5}, \tau_j)} \right) - w_4 \left( \frac{\hat{W}_k}{\text{Slack}_j + 10^{-5}} \right) - w_5 \cdot \text{TailRisk}(n_k)$$

where $T_{\text{net}}$ is the sum of link propagation, queuing, and transmission delay along the path to $n_k$, and $\text{Slack}_j$ is the job's remaining deadline budget after accounting for network and queuing cost.

**The key idea:** normalizing network cost by task duration ($T_{\text{net}} / \tau_j$) makes the penalty *execution-relative*. A 1ms HFT-style task treats a 2ms network hop as expensive and stays local; a 300ms ML batch job treats the same hop as negligible and offloads freely to an idle remote core. Weights are tuned via an automated 4D grid search (`distributed_scheduler/algorithms/grid_search.py`).

---

## Results

The tables report means across **20 random seeds** per scenario, from `results/summary_metrics.json`, produced by `python -m distributed_scheduler.experiments.run_all`.

### Latency-critical & mixed workloads

| Scenario | Scheduler | Mean Latency | P99 Tail Latency | Throughput | Deadline Miss Rate |
|---|---|---:|---:|---:|---:|
| **HFT Financial** | Global Round Robin | 5.17 ms | 8.01 ms | 300.6 j/s | 40.15% |
| **HFT Financial** | **TailGuard** | **3.49 ms** | **5.95 ms** | **502.1 j/s** | **0.02%** |
| **Network Constrained** | Global Round Robin | 4.23 ms | 6.98 ms | 264.1 j/s | 47.40% |
| **Network Constrained** | Global Least Loaded | 4.30 ms | 7.00 ms | 295.5 j/s | 41.15% |
| **Network Constrained** | **TailGuard** | **3.50 ms** | **5.97 ms** | **501.9 j/s** | **0.06%** |
| **Mixed Financial** (70% HFT / 30% analytics) | Global FCFS | 29.99 ms | 76.34 ms | 376.0 j/s | 6.60% |
| **Mixed Financial** | Global Least Loaded | 28.95 ms | 58.53 ms | 387.1 j/s | 3.82% |
| **Mixed Financial** | **TailGuard** | **27.57 ms** | **55.90 ms** | **394.8 j/s** | **1.93%** |

On the HFT and network-constrained synthetic scenarios, TailGuard reports sub-6 ms p99 latency and fewer missed deadlines than round robin. In the HFT scenario it ties global FCFS; on batch workloads, least-loaded scheduling can outperform it. These are simulation and trace-replay results, not production deployment measurements.

<details>
<summary><strong>Full 7-scenario × 4-scheduler results table</strong> (click to expand)</summary>

| Scenario | Scheduler | Mean Latency | P99 Tail Latency | Throughput | Deadline Miss Rate | CPU Util. |
|---|---|---:|---:|---:|---:|---:|
| HFT Financial | Global FCFS | 3.49 ms | 5.95 ms | 502.1 j/s | 0.02% | 7.8% |
| HFT Financial | Global Round Robin | 5.17 ms | 8.01 ms | 300.6 j/s | 40.15% | 7.8% |
| HFT Financial | Global Least Loaded | 5.17 ms | 8.01 ms | 300.3 j/s | 40.21% | 7.8% |
| HFT Financial | TailGuard | 3.49 ms | 5.95 ms | 502.1 j/s | 0.02% | 7.8% |
| Heavy ML Compute | Global FCFS | 732.60 ms | 2192.56 ms | 24.1 j/s | 16.40% | 63.7% |
| Heavy ML Compute | Global Round Robin | 716.02 ms | 2067.77 ms | 25.9 j/s | 14.00% | 64.3% |
| Heavy ML Compute | Global Least Loaded | 444.36 ms | 1633.70 ms | 25.4 j/s | 12.90% | 57.4% |
| Heavy ML Compute | TailGuard | 662.83 ms | 2007.63 ms | 25.7 j/s | 15.15% | 64.1% |
| Network Constrained | Global FCFS | 3.49 ms | 5.95 ms | 502.1 j/s | 0.02% | 7.8% |
| Network Constrained | Global Round Robin | 4.23 ms | 6.98 ms | 264.1 j/s | 47.40% | 7.8% |
| Network Constrained | Global Least Loaded | 4.30 ms | 7.00 ms | 295.5 j/s | 41.15% | 7.8% |
| Network Constrained | TailGuard | 3.50 ms | 5.97 ms | 501.9 j/s | 0.06% | 7.8% |
| Heterogeneous Cloud | Global FCFS | 44.81 ms | 93.02 ms | 179.9 j/s | 1.08% | 34.3% |
| Heterogeneous Cloud | Global Round Robin | 44.99 ms | 82.92 ms | 181.7 j/s | 0.14% | 34.3% |
| Heterogeneous Cloud | Global Least Loaded | 45.15 ms | 82.94 ms | 181.5 j/s | 0.22% | 34.3% |
| Heterogeneous Cloud | TailGuard | 44.48 ms | 82.51 ms | 181.7 j/s | 0.14% | 34.3% |
| Real Spark Trace | Global FCFS | 276.44 ms | 804.68 ms | 21.8 j/s | 18.49% | 29.8% |
| Real Spark Trace | Global Round Robin | 270.11 ms | 674.65 ms | 24.1 j/s | 14.29% | 29.8% |
| Real Spark Trace | Global Least Loaded | 239.43 ms | 505.65 ms | 25.1 j/s | 14.41% | 29.8% |
| Real Spark Trace | TailGuard | 283.02 ms | 757.04 ms | 24.2 j/s | 14.66% | 29.8% |
| Real OpenStack Trace | Global FCFS | 43.94 ms | 79.80 ms | 59.8 j/s | 0.33% | 11.5% |
| Real OpenStack Trace | Global Round Robin | 45.68 ms | 82.71 ms | 60.0 j/s | 0.00% | 11.6% |
| Real OpenStack Trace | Global Least Loaded | 45.69 ms | 82.92 ms | 60.0 j/s | 0.00% | 11.5% |
| Real OpenStack Trace | TailGuard | 44.89 ms | 82.42 ms | 60.0 j/s | 0.00% | 11.5% |
| Mixed Financial | Global FCFS | 29.99 ms | 76.34 ms | 376.0 j/s | 6.60% | 45.7% |
| Mixed Financial | Global Round Robin | 28.88 ms | 57.15 ms | 388.5 j/s | 3.50% | 45.6% |
| Mixed Financial | Global Least Loaded | 28.95 ms | 58.53 ms | 387.1 j/s | 3.82% | 45.7% |
| Mixed Financial | TailGuard | 27.57 ms | 55.90 ms | 394.8 j/s | 1.93% | 45.7% |

On throughput-oriented batch scenarios (Heavy ML Compute, Real Spark Trace), Least-Loaded's pure load-balancing edges out TailGuard on raw mean latency — the tradeoff is explicit: TailGuard optimizes for deadline reliability and tail bound under network cost, not for minimizing average latency on unconstrained batch jobs. See `docs/experiments.md` for full methodology.

</details>

### Feature ablation study

Removing the execution-normalized network penalty term causes deadline reliability to collapse — this is the core empirical justification for the scoring function's design:

| Variant | Mean Latency | P99 Tail Latency | Throughput | Deadline Miss Rate |
|---|---:|---:|---:|---:|
| **Full TailGuard** | **3.54 ms** | **5.95 ms** | **490.4 j/s** | **0.1%** |
| No Network Penalty | 4.56 ms | 11.03 ms | 144.0 j/s | **70.7%** |

*(Full ablation table, including the queue-estimator and memory-check variants, is in `results/ablation_study.csv`.)*

---

## Visual Analytics

<table>
<tr>
<td width="33%"><img src="plots/average_latency_comparison.png" alt="Average latency comparison"></td>
<td width="33%"><img src="plots/tail_latency_p95_p99.png" alt="P95 / P99 tail latency comparison"></td>
<td width="33%"><img src="plots/throughput_comparison.png" alt="Throughput comparison"></td>
</tr>
<tr>
<td width="33%"><img src="plots/latency_cdf_curves.png" alt="Latency CDF curves"></td>
<td width="33%"><img src="plots/deadline_miss_rate.png" alt="Deadline miss rate"></td>
<td width="33%"><img src="plots/cpu_utilization.png" alt="CPU utilization"></td>
</tr>
</table>

The full interactive version — with the scoring function, complete results tables, and resume highlights — lives at [`results/interactive_report.html`](results/interactive_report.html) (open locally in a browser; see the walkthrough GIF above).

---

## Quickstart

```bash
# Clone repository
git clone https://github.com/S-G-mathematics/TailGuard.git
cd TailGuard

# Set up virtual environment
python -m venv venv
venv\Scripts\activate  # On Linux/macOS: source venv/bin/activate

# Install dependencies
pip install simpy networkx numpy pandas matplotlib pytest

# Run the full 7-scenario, 20-seed experiment suite
python -m distributed_scheduler.experiments.run_all

# Run the pytest suite
python -m pytest -v
```

See [REPRODUCIBILITY.md](REPRODUCIBILITY.md) for the complete reproduction guide, including deterministic seeding and LaTeX paper compilation steps.

---

## Repository Structure

```
TailGuard/
├── README.md                           # You are here
├── REPRODUCIBILITY.md                  # Full reproduction guide
├── CITATION.cff                        # Citation metadata
├── paper/
│   ├── latency_aware_scheduling.tex    # LaTeX paper source
│   ├── latency_aware_scheduling.pdf    # Research manuscript (PDF)
│   └── references.bib                  # BibTeX citations
├── docs/
│   ├── architecture.md                 # System architecture specification
│   ├── algorithm.md                    # Algorithm derivation & complexity
│   ├── experiments.md                  # Experimental methodology
│   └── ebpf_design.md                  # Linux sched_ext / eBPF future-work design
├── presentation/
│   └── TailGuard_Presentation.md       # 10-slide presentation deck
├── demo/
│   └── demo_script.md                  # 5-minute live demo script
├── media/                              # Screen-recording GIF
├── distributed_scheduler/              # Core Python simulator
│   ├── algorithms/                     # FCFS, Round Robin, Least Loaded, TailGuard, grid search
│   ├── simulator/                      # CPU (MLFQ), memory, network, node, process, metrics
│   ├── workloads/                      # Poisson generator, Spark/OpenStack trace loaders
│   ├── visualization/                  # Plot + interactive HTML report generation
│   └── experiments/                    # Full benchmark suite + ablation runner
├── plots/                              # Publication-quality PNG figures
├── results/                            # Metrics JSON, ablation CSV, interactive HTML dashboard
└── tests/                              # Pytest suite (simulator, network, algorithms)
```

---

## Citation

```bibtex
@software{gupta2026tailguard,
  author = {Shivansh Gupta},
  title = {TailGuard: A Tail-Latency Optimized Distributed Scheduler},
  year = {2026},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/S-G-mathematics/TailGuard}}
}
```

---

## License

The existing project documentation identifies MIT as the intended license. A standalone license file should be confirmed and added by the rights holder before relying on that grant.
