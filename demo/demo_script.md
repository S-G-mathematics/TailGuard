# TailGuard 5-Minute Technical Demo Script

This script provides a 5-minute presentation walkthrough for interviews or project demonstrations.

---

## 1. Opening Statement (0:00 - 0:45)

> *"Hi everyone. Today I'm presenting **TailGuard**, a tail-latency and deadline-aware distributed OS scheduler simulator designed for quantitative trading platforms and low-latency cloud infrastructure.*
>
> *The problem we solve is simple: in distributed systems, traditional OS schedulers operate with zero network awareness, while distributed orchestrators operate on second-scale polling loops. In high-frequency trading where execution signals must meet microsecond deadlines, naive placement across high-latency network links causes severe deadline breaches."*

---

## 2. Architecture & Algorithmic Innovation (0:45 - 2:00)

> *"To solve this, we designed TailGuard. At its core is an **Execution-Relative Mathematical Score Function**:*
>
> $$S(j, n_k, t) = w_1 (1 - U_k^{\text{cpu}}) + w_2 (1 - U_k^{\text{mem}}) - w_3 \left(\frac{T_{\text{net}}}{\tau_j}\right) - w_4 \left(\frac{\hat{W}_k}{\text{Slack}_j}\right) - w_5 \cdot \text{TailRisk}(n_k)$$
>
> *The key breakthrough is normalizing network delay $T_{\text{net}}$ by task burst duration $\tau_j$. For microsecond HFT tasks, network cost is high, keeping jobs local to prevent latency spikes. For heavy ML jobs, network cost is negligible, allowing aggressive remote core offloading."*

---

## 3. Live Benchmark Execution (2:00 - 3:30)

Execute command live in terminal:
```bash
python -m distributed_scheduler.experiments.run_all
```

Point to terminal output:
> *"Here we are running our 7 benchmark scenarios across 20 independent random seeds. Notice how the simulator evaluates synthetic HFT workloads, heavy compute ML clusters, asymmetric bottleneck networks, real-world Apache Spark task traces, and OpenStack Cloud VM traces."*

---

## 4. Results & Ablation Walkthrough (3:30 - 4:30)

Open interactive report in browser: [interactive_report.html](file:///d:/OS,CN/results/interactive_report.html) or point to PDF figures:
> *"Looking at the quantitative results:*
> 1. *On HFT workloads, TailGuard maintains a **$5.95\text{ ms}$ $p_{99}$ tail latency** and **0.1% deadline miss rate**, compared to Round-Robin which suffers a **41.9% miss rate**.*
> 2. *In our feature ablation study, disabling the network penalty term causes deadline miss rates to collapse to **70.7%**, proving the mathematical necessity of our execution-normalized network penalty."*

---

## 5. Conclusion & Kernel Future Work (4:30 - 5:00)

> *"In summary, TailGuard delivers a defensible, research-grade scheduling framework suitable for low-latency quantitative infrastructure. We have also authored a Linux `sched_ext` eBPF C module architecture guide (`docs/ebpf_design.md`) for sub-microsecond in-kernel execution. Thank you!"*
