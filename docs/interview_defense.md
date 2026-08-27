# TailGuard Technical Interview Defense Guide

This guide prepares you to defend TailGuard in **Quantitative Researcher**, **HFT Systems Engineer**, or **Distributed Systems** interviews.

---

## Question 1: Why not just use Least-Loaded scheduling?

> **Answer**:
> "Least-Loaded scheduling only considers CPU queue depth or utilization at the target node. It is entirely blind to network interconnect topology, link propagation latency, payload migration size, and task deadline slack. In distributed or network-constrained clusters (e.g., cross-rack or multi-region networks), Least-Loaded routinely offloads a $1\text{ms}$ HFT task to a remote machine across a $25\text{ms}$ link, causing catastrophic deadline breaches (**39.5% miss rate** in our experiments). TailGuard incorporates execution-relative network delay normalization ($\frac{T_{\text{net}}}{\tau_j}$), ensuring tasks are only migrated when compute gains outweigh network transport costs."

---

## Question 2: Why optimize for $p_{99}$ tail latency instead of average latency?

> **Answer**:
> "In quantitative trading and high-frequency execution pipelines, average latency is a misleading metric because system performance exhibits heavy-tailed distributions. A trading algorithm with a $1\text{ms}$ mean turnaround latency that experiences occasional $100\text{ms}$ tail latency spikes will incur severe adverse selection and execution slippage on market orders. TailGuard incorporates an explicit Tail Risk Penalty term ($w_5 \cdot \text{TailRisk}$) that penalizes nodes with high queue variance, bounding $p_{99}$ tail latency under microsecond targets."

---

## Question 3: Why is network-aware scheduling necessary when networks are getting faster (100GbE / RDMA)?

> **Answer**:
> "While raw link bandwidth has scaled to 100GbE and RDMA reduces host OS stack overhead, physical propagation latency (speed of light in fiber, $\approx 5\mu\text{s/km}$) and interconnect switch hop contention remain fundamental limits. Furthermore, in cloud and edge environments, inter-rack or inter-zone links remain heavily oversubscribed. Network-aware scheduling ensures that placement decisions dynamically account for dynamic link bandwidth queuing under traffic bursts."

---

## Question 4: Why use a discrete-event simulator (SimPy) instead of deploying on a real production cluster or Kubernetes?

> **Answer**:
> "Simulators provide deterministic, reproducible experimental control over stochastic workload arrival distributions, network link latencies, and edge failures—enabling multi-seed Monte Carlo evaluations ($\mu \pm \sigma$ across 20 seeds) impossible on non-deterministic physical hardware. Additionally, simulator validation allowed us to rapidly explore 56 hyperparameter candidate configurations on the 4D weight simplex before committing to a Linux `sched_ext` eBPF C kernel implementation."

---

## Question 5: What is the core Operating Systems (OS) contribution?

> **Answer**:
> "The core OS contribution is the unified mini-node abstractions incorporating multi-core dispatching (Multi-Level Feedback Queue with starvation age boosting), physical memory manager allocation/OOM queues, and kernel-space eBPF telemetry hooks that expose real-time node state to global schedulers without user-space polling overhead."

---

## Question 6: What is the core Computer Networks (CN) contribution?

> **Answer**:
> "The core CN contribution is modeling dynamic link bandwidth resource queuing and graph-based propagation latencies directly inside the scheduling placement loop, coupling network transfer cost with application task burst durations."

---

## Question 7: What is the primary novel contribution of TailGuard?

> **Answer**:
> "The primary novelty is **Execution-Relative Network Cost Normalization** ($\frac{T_{\text{net}}}{\tau_j}$) coupled with **Deadline Slack Ratios**. This allows a single mathematical utility function to dynamically adapt across microsecond HFT tasks and heavy ML compute jobs without manual policy re-configuration."
