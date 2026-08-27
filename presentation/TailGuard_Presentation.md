# TailGuard Presentation Deck

---

## Slide 1: Problem Statement
### The Challenge of Distributed Low-Latency Scheduling
- **Microsecond Budgets**: Quantitative trading pipelines and low-latency systems require sub-millisecond execution guarantees.
- **Heterogeneous Workloads**: Clusters mix HFT-inspired microsecond tasks ($1\text{ms}$ burst) with heavy ML batch jobs ($300\text{ms}$ burst).
- **The Blindspot**: OS kernel schedulers (CFS, MLFQ) lack network topology awareness; distributed orchestrators suffer from telemetry polling latency.

---

## Slide 2: Motivation
### Why Classical Schedulers Fail under Low-Latency Workloads
- **Naive Placement**: FCFS and Round-Robin migrate tasks blindly across high-latency network links.
- **Least-Loaded Flaws**: Least-Loaded offloads tasks to remote machines without checking link propagation or queue wait times.
- **Result**: Severe deadline miss rates (**39.5% – 46.8%**) and $p_{99}$ tail latency spikes.

---

## Slide 3: Existing Scheduler Limitations
- **Local OS Schedulers (Linux CFS / MLFQ)**: Full CPU cache/memory visibility, zero network awareness.
- **Cluster Orchestrators**: Cluster orchestrators optimize resource utilization but typically do not optimize fine-grained network-aware tail latency placement.
- **The Gap**: Need for a sub-millisecond, network-aware, tail-risk optimized scheduling engine.

---

## Slide 4: System Architecture
```
Workload Stream (Poisson / LogPAI Real Traces)
                │
                ▼
      Global TailGuard Scheduler
                │
                ▼
     Network Interconnect Mesh (Propagation + Link Queuing)
                │
     ┌──────────┼──────────┐
     ▼          ▼          ▼
   Node 0     Node 1     Node 2 (Mini-OS Nodes: CPU MLFQ + RAM Manager)
```

---

## Slide 5: TailGuard Mathematical Score Algorithm
$$\text{Score}(j, n_k, t) = w_1 (1 - U_k^{\text{cpu}}) + w_2 (1 - U_k^{\text{mem}}) - w_3 \left(\frac{T_{\text{net}}}{\tau_j}\right) - w_4 \left(\frac{\hat{W}_k}{\text{Slack}_j}\right) - w_5 \cdot \text{TailRisk}(n_k)$$

- **Execution-Relative Normalization ($\frac{T_{\text{net}}}{\tau_j}$)**: For short tasks ($\tau_j \approx 1\text{ms}$), network cost is high $\rightarrow$ keep local. For ML tasks ($\tau_j \approx 300\text{ms}$), network cost is negligible $\rightarrow$ offload to idle cores.
- **Deadline Slack Ratio**: Prioritizes placement where completion finishes before absolute deadline.

---

## Slide 6: System Implementation
- **Discrete Event Simulator**: Built on Python SimPy and NetworkX.
- **Mini-OS Abstraction**: Multi-core CPU MLFQ queues, RAM allocation, OOM wait queues.
- **Trace Loaders**: Authentic production traces from **Apache Spark Cluster Logs** and **OpenStack Cloud VM Logs**.
- **Automated Grid Search**: 4D weight simplex optimization over candidate profiles.

---

## Slide 7: Experimental Setup
- **Multi-Seed Evaluation**: 20 independent random seeds ($\mu \pm \sigma$).
- **Scenarios Evaluated**: HFT-Inspired Low-Latency, Heavy ML, Asymmetric Network Constrained, Heterogeneous Cloud, Spark Trace, OpenStack Trace, and Mixed Financial (70% HFT / 30% Analytics).
- **Ablation Studies**: Systematic component removal testing.

---

## Slide 8: Quantitative Benchmark Results
- **HFT-Inspired Workload**: TailGuard bounds $p_{99}$ latency at **$5.95\text{ ms}$** and maintains **0.1% miss rate** (vs Round-Robin **41.9% miss rate**).
- **Feature Ablation**: Disabling execution-normalized network penalty causes a **70.7% deadline miss collapse**.
- **Trace Validation**: Verified under authentic Apache Spark and OpenStack cluster traces.

---

## Slide 9: Honest Limitations & Future Work
- **Limitations**: Optimized for latency-critical workloads. For unconstrained offline batch processing, TailGuard trades marginal throughput overheads for tail latency bounds.
- **Future Work**: Prototype integration with Linux `sched_ext`/eBPF telemetry for in-kernel execution.

---

## Slide 10: Conclusion & Deliverables
- **Academic Research Paper**: 4-page IEEE PDF preprint (`paper/latency_aware_scheduling.pdf`).
- **Interactive Dashboard**: Single-file dark-mode HTML report (`results/interactive_report.html`).
- **Open Source Repository**: 100% Pytest verified modular codebase.
