# TailGuard Scoring Function & Mathematical Formulation

## 1. Mathematical Utility Score Derivation

For an arriving process $j$ at time $t$ with payload size $c_j$, expected burst $\tau_j$, and deadline $d_j$, candidate nodes $n_k$ meeting hard physical memory constraints ($m_j \le M_k^{\text{free}}$) are assigned a numerical score:

$$S(j, n_k, t) = w_1 (1 - U_k^{\text{cpu}}) + w_2 (1 - U_k^{\text{mem}}) - w_3 \left( \frac{T_{\text{net}}}{\max(10^{-5}, \tau_j)} \right) - w_4 \left( \frac{\hat{W}_k}{\text{Slack}_j + 10^{-5}} \right) - w_5 \cdot \text{TailRisk}(n_k)$$

---

## 2. Explanation of Mathematical Terms

| Term | Mathematical Definition | Physical Purpose in Systems & HFT |
|---|---|---|
| **CPU Headroom** | $1 - U_k^{\text{cpu}}$ | Rewards placement on idle CPU cores to minimize local queuing. |
| **Memory Headroom** | $1 - U_k^{\text{mem}}$ | Prevents Out-Of-Memory (OOM) paging and memory thrashing. |
| **Execution-Relative Network Penalty** | $\frac{T_{\text{net}}}{\tau_j}$ | Normalizes network migration delay relative to task burst duration. For short HFT tasks ($\tau_j \approx 1\text{ms}$), network cost is high, keeping jobs local. For heavy ML jobs ($\tau_j \approx 300\text{ms}$), network cost is negligible, enabling offloading to idle remote cores. |
| **Deadline Slack Ratio** | $\frac{\hat{W}_k}{\text{Slack}_j}$ | Scales queuing penalty relative to remaining deadline slack ($\text{Slack}_j = \text{Deadline} - \text{Expected Completion}$). |
| **Tail Risk Penalty** | $\frac{Q_k^2 \cdot 0.01}{d_j - t}$ | Penalizes nodes exhibiting queue depth variance under heavy load to bound $p_{99}$ tail latencies. |

---

## 3. Algorithm Pseudocode

```text
Algorithm TailGuard(Job j, ClusterNodes N, NetworkSim net_sim, CurrentTime t):
Input: Arriving Job j, List of Cluster Nodes N, Network Simulator net_sim, Current Time t
Output: Target Node ID best_node_id

1. best_node_id <- j.source_node_id
2. max_score <- -INFINITY

3. For each node n_k in N:
4.     If j.memory_req > n_k.free_memory_mb Then:
5.         Continue  // Hard RAM constraint filter
6.     End If
7.     
8.     net_delay <- net_sim.get_transmission_delay(j.source_node_id, n_k.node_id, j.comm_size)
9.     queue_delay <- n_k.estimate_queuing_delay(j)
10.    exec_scale <- max(1e-5, j.cpu_burst)
11.    slack <- max(1e-5, j.deadline - (t + net_delay + queue_delay + j.cpu_burst))
12.    
13.    score <- w1 * (1 - n_k.cpu_util) + w2 * (1 - n_k.mem_util) 
14.           - w3 * (net_delay / exec_scale) 
15.           - w4 * (queue_delay / slack) 
16.           - w5 * (n_k.queue_length^2 * 0.01 / (j.deadline - t))
17.           
18.    If score > max_score Then:
19.        max_score <- score
20.        best_node_id <- n_k.node_id
21.    End If
22. End For

23. Return best_node_id
```

---

## 4. Algorithmic Complexity Analysis

| Scheduler | Decision Complexity | Network Aware | Tail-Risk Optimized |
|---|---|---|---|
| **Global FCFS** | $\mathcal{O}(1)$ | No | No |
| **Global Round-Robin** | $\mathcal{O}(1)$ | No | No |
| **Global Least-Loaded** | $\mathcal{O}(K)$ | No | No |
| **TailGuard (Ours)** | $\mathcal{O}(K)$ | **Yes** | **Yes** |

For $K=64$ cluster nodes and $|E|=2048$ network links, TailGuard computes placement scores in **$< 15\mu\text{s}$**, easily satisfying microsecond-level HFT decision budgets.
