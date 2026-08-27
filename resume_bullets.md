# TailGuard Resume Bullets & CV Formatting

---

## 1. One-Line Resume Bullet (Quantitative Researcher / HFT Systems)
> Designed and implemented **TailGuard**, a tail-latency optimized distributed OS scheduler simulator combining CPU MLFQ queues, memory pressure tracking, and execution-normalized network placement; achieved 0.1% deadline miss rates on latency-critical workloads.

---

## 2. Two-Line Detailed Bullet (Systems Engineer / Quantitative Infrastructure)
> - Architected **TailGuard**, a Python discrete-event simulator evaluating low-latency distributed scheduling algorithms across synthetic HFT stress workloads and real production traces (Apache Spark & OpenStack).
> - Developed an execution-normalized multi-objective scoring function ($\frac{T_{\text{net}}}{\tau_j}$) validated across 20-seed Monte Carlo runs, bounding $p_{99}$ tail latency at $5.95\text{ms}$ and reducing deadline miss rates from 41.9% to 0.1%.

---

## 3. Academic Research CV Version (Research Gate / arXiv / Graduate Applications)
> **TailGuard: A Tail-Latency and Deadline-Aware Distributed Scheduler**  
> *Systems Research Laboratory | Python, SimPy, NetworkX, LaTeX, eBPF*
> - Engineered a modular discrete-event simulation engine integrating multi-core CPU scheduling (FCFS, SJF, RR, MLFQ), physical RAM management, and dynamic link bandwidth queuing.
> - Formulated a novel score function incorporating execution-relative network penalties, deadline slack ratios, and tail risk penalties, verified via automated 4D weight simplex grid search.
> - Authored an IEEE double-column research preprint (`paper/latency_aware_scheduling.pdf`) and an eBPF `sched_ext` Linux kernel module architecture specification (`docs/ebpf_design.md`).

---

## 4. LinkedIn Project Description
> **TailGuard — Distributed OS Scheduler Simulator for Low-Latency Computing**  
> Built a research-grade distributed operating system and computer networks simulator in Python (SimPy + NetworkX) designed for high-frequency trading (HFT) and quantitative infrastructure. 
> 
> Key Accomplishments:
> - **Execution-Relative Cost Normalization**: Solved cross-rack migration thrashing by scaling network penalties against task burst duration ($\frac{T_{\text{net}}}{\tau_j}$).
> - **20-Seed Empirical Confidence Intervals**: Benchmark evaluations reporting mean $\pm$ standard deviation bounds across 7 workload scenarios.
> - **Trace-Driven Validation**: Evaluated on authentic production logs from Apache Spark cluster task traces and OpenStack Cloud VM traces.
> - **Feature Ablation Study**: Proved that removing network latency awareness causes a 70.7% deadline miss collapse.
> - **Deliverables**: IEEE paper preprint PDF, interactive HTML report dashboard, Linux eBPF kernel architecture guide, and 100% Pytest verified codebase.
