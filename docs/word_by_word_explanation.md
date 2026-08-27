# Complete Word-by-Word Resume Breakdown & Context Guide

This document breaks down **EVERY SINGLE WORD AND PHRASE** in your resume bullet points, detailing its literal meaning, its exact context in the TailGuard codebase, and what to say during an interview.

---

## 📌 HEADER Breakdown

### `Tail-Latency Optimized`
- **Literal Meaning**: Minimizing the worst-case delays (99th percentile, $p_{99}$) rather than just average latency.
- **Project Context**: `TailGuard` includes an explicit Tail Risk Penalty term ($-w_5 \cdot \text{TailRisk}$) that penalizes nodes with high queue variance ($Q_k^2$), preventing outlier jobs from taking 100ms.
- **Interview Line**: *"In trading systems, average latency is misleading. We optimize for p99 tail latency so 99 out of 100 jobs finish under strict microsecond targets."*

### `Distributed OS Scheduler`
- **Literal Meaning**: A scheduling system operating across multiple interconnected computers (distributed) while modeling local Operating System kernel abstractions (CPU dispatching, RAM allocation).
- **Project Context**: Located in `distributed_scheduler/simulator/node.py` and `distributed_scheduler/algorithms/tailguard.py`.
- **Interview Line**: *"It's a global scheduler that manages tasks across a 64-node cluster by coordinating with mini-OS instances running on each node."*

### `Systems, Simulation, Optimization`
- **Literal Meaning**: The three core engineering domains of this project.
- **Project Context**:
  - *Systems*: OS CPU queues (MLFQ), RAM managers, network link queuing.
  - *Simulation*: Discrete-event engine built on SimPy and NetworkX.
  - *Optimization*: 4D weight simplex grid search finding optimal utility weights $\mathbf{w}^*$.

---

## 📌 BULLET 1 Breakdown

### `Architected`
- **Literal Meaning**: Designed, structured, and implemented the software components from ground zero.
- **Project Context**: You designed the entire package hierarchy in `distributed_scheduler/`: `simulator/`, `algorithms/`, `workloads/`, `visualization/`, `experiments/`.

### `network-aware`
- **Literal Meaning**: Considering network cable propagation latency, payload size, and bandwidth queuing before placing a task on a computer.
- **Project Context**: Standard schedulers assume network transport takes 0ms. TailGuard evaluates $T_{\text{net}} = \text{prop}(e) + \text{Queue}_{\text{link}}(e) + \frac{\text{Payload}}{\text{Bandwidth}}$ in `distributed_scheduler/simulator/network.py`.
- **Interview Line**: *"Unlike Linux or Kubernetes which ignore network transmission delay, TailGuard calculates network latency before sending a job to another machine."*

### `distributed scheduler simulator`
- **Literal Meaning**: A software engine that simulates time step-by-step to test distributed task placement.
- **Project Context**: Driven by SimPy (`simpy.Environment`) in `distributed_scheduler/simulator/engine.py`.

### `in Python`
- **Literal Meaning**: Built using Python 3.11+, leveraging `SimPy` (discrete event engine), `NetworkX` (graph topology), `NumPy` (matrices & statistics), and `Pandas` (telemetry).

### `across 64-node cluster topologies`
- **Literal Meaning**: A network graph representing 64 interconnected compute servers ($K=64$).
- **Project Context**: Created in `distributed_scheduler/experiments/run_all.py` using `setup_cluster()`. Nodes are connected via intra-rack links ($1\text{ms}$) and cross-rack bottleneck links ($25\text{ms}$).
- **Interview Line**: *"We tested scalability up to 64 nodes. At K=64, TailGuard evaluates the scoring function in under 15 microseconds per job."*

### `integrating multi-core MLFQ CPU queues`
- **Literal Meaning**: Multi-Level Feedback Queue (MLFQ) is an OS scheduling algorithm with 3 priority queues ($q_0=5\text{ms}$, $q_1=20\text{ms}$, $q_2=\text{FCFS}$) and age boosting.
- **Project Context**: Defined in `distributed_scheduler/simulator/cpu.py`. Short HFT tasks run in Tier 0; long tasks get demoted to Tier 1 and 2. Every 100ms, starving tasks are boosted back to Tier 0.

### `RAM allocation`
- **Literal Meaning**: Tracking physical RAM capacity ($8192\text{MB}$ per node) and available headroom.
- **Project Context**: Defined in `distributed_scheduler/simulator/memory.py`. If a process needs more RAM than is free ($m_j > M_k^{\text{free}}$), the node blocks the job to prevent Out-Of-Memory (OOM) crashing.

### `graph-based network latency propagation`
- **Literal Meaning**: Using graph theory (`NetworkX`) to find shortest network paths and compute link delays.
- **Project Context**: Defined in `distributed_scheduler/simulator/network.py`. Sums propagation delay and dynamic link bandwidth queuing for migrating payloads.

### `and 56-candidate weight simplex optimization`
- **Literal Meaning**: Grid search evaluating 56 candidate weight vectors $[w_1, w_2, w_3, w_4]$ constrained on the unit 4D simplex ($\sum w_i = 1.0$).
- **Project Context**: Implemented in `distributed_scheduler/algorithms/grid_search.py`. Finds optimal weights for HFT ($\mathbf{w}^* = [0.20, 0.20, 0.40, 0.20]^T$) and ML compute ($\mathbf{w}^* = [0.00, 0.00, 0.25, 0.75]^T$).

---

## 📌 BULLET 2 Breakdown

### `Evaluated`
- **Literal Meaning**: Subjected the scheduler to quantitative benchmarking and empirical testing.
- **Project Context**: Ran benchmark scenarios via `distributed_scheduler/experiments/run_all.py`.

### `7 workload scenarios`
- **Literal Meaning**: 7 distinct traffic profiles tested:
  1. HFT-Inspired Low-Latency ($\lambda=500\text{ jobs/s}$, burst $1-6\text{ms}$)
  2. Heavy Compute ML ($\lambda=35\text{ jobs/s}$, burst $100-600\text{ms}$)
  3. Asymmetric Network Constrained ($1\text{ms}$ vs $25\text{ms}$ bottleneck)
  4. Heterogeneous Mixed Cloud
  5. Real Apache Spark Trace (`Spark_2k.log`)
  6. Real OpenStack Trace (`OpenStack_2k.log`)
  7. Mixed Financial Pipeline (70% HFT order execution / 30% background analytics)

### `over 20 independent seeds`
- **Literal Meaning**: Executed every experiment 20 times using random seeds $s=1, 2, \dots, 20$.
- **Project Context**: Calculates **Mean $\pm$ Standard Deviation ($\mu \pm \sigma$)** confidence intervals in `run_all.py` to guarantee statistical rigor.

### `using low-latency streams (500 jobs/s)`
- **Literal Meaning**: High Poisson arrival rate where 500 tasks arrive per second ($\lambda = 500\text{ jobs/s}$).
- **Project Context**: Generated in `distributed_scheduler/workloads/generator.py` to create 60%–90% cluster utilization stress.

### `and 2,000+ production trace events`
- **Literal Meaning**: Log events parsed from real industry cluster runs.
- **Project Context**: Ingested via `distributed_scheduler/workloads/trace_loader.py` from LogPAI datasets (`Spark_2k.log` and `OpenStack_2k.log`).

### `reducing deadline misses from 41.9% to 0.1%`
- **Literal Meaning**: Massive reduction in failed jobs that exceeded their target deadline.
- **Project Context**: Round-Robin missed 41.9% of deadlines because it blindly sent 1ms tasks across slow 25ms cross-rack links. TailGuard kept short tasks local, dropping misses to **0.1%**.

### `achieving 5.95ms p99 latency`
- **Literal Meaning**: 99% of all jobs completed in under $5.95\text{ms}$ total turnaround time.
- **Project Context**: Bounded worst-case tail latency on ultra-low latency workloads.

### `and 490.4 jobs/s throughput`
- **Literal Meaning**: Successfully completing 490.4 jobs per second out of 500 submitted (98.1% cluster completion efficiency under heavy saturation).
