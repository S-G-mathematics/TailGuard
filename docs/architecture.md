# TailGuard System Architecture & Design Specification

## Overview
**TailGuard** is a distributed Operating System and Computer Networks discrete-event simulator engineered to evaluate low-latency, tail-risk optimized resource scheduling across heterogeneous computing clusters.

---

## 1. High-Level Architecture Diagram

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

---

## 2. Core Subsystem Breakdown

### 2.1 Process Lifecycle Subsystem (`distributed_scheduler/simulator/process.py`)
- **Process Control Block (PCB)**: Encapsulates process metadata: `process_id`, `arrival_time`, `cpu_burst`, `memory_req`, `priority`, `deadline`, `comm_size`, `source_node_id`, `workload_type`.
- **State Machine**:
  - `CREATED` $\rightarrow$ `TRANSIENT` (migrating over network) $\rightarrow$ `READY` (queued in CPU ready queue) $\rightarrow$ `RUNNING` $\rightarrow$ `COMPLETED` / `FAILED_DEADLINE` / `BLOCKED_MEMORY`.

### 2.2 Mini-OS Compute Node (`distributed_scheduler/simulator/node.py`)
- **CPU Subsystem**: Multi-core CPU scheduling supporting FCFS, SJF, Round-Robin, Priority, and **Multi-Level Feedback Queue (MLFQ)** ($q_0=5\text{ms}, q_1=20\text{ms}, q_2=\text{FCFS}$) with starvation age boosting.
- **Memory Management**: `MemoryManager` simulating contiguous physical RAM allocation, tracking active utilization $U_k^{\text{mem}}$, and managing Out-Of-Memory (OOM) wait queues.
- **Queuing Delay Estimator**: Computes estimated wait time: $\hat{W}_k = \frac{\sum_{p \in Q_k} \text{Remaining Burst}(p)}{C_k}$.

### 2.3 Network Interconnect Mesh (`distributed_scheduler/simulator/network.py`)
- **Graph Topology**: Modeled using `NetworkX` graph topologies.
- **Dynamic Link Queuing**: Point-to-point links wrap `simpy.Resource` bandwidth queues to model packet transmission delays under link contention:
  $$T_{\text{net}}(n_{\text{src}}, n_k, c_j) = \sum_{e \in P(n_{\text{src}}, n_k)} \left( \text{prop}(e) + \text{Queue}_{\text{link}}(e) + \frac{c_j \cdot 1024}{\text{bw}(e)} \right)$$

### 2.4 Simulated eBPF Kernel Telemetry (`distributed_scheduler/simulator/ebpf_telemetry.py`)
- Simulates in-kernel telemetry sampling (mimicking Linux `sched_ext` eBPF maps), collecting instantaneous CPU utilization, memory pressure, and DSQ ready queue length directly from kernel memory.

---

## 3. Data Flow Execution Sequence
1. **Workload Submission**: Poisson generator or LogPAI trace parser submits jobs into `SimulationEngine`.
2. **Global Placement Decision**: `TailGuardScheduler` inspects cluster node telemetry, evaluates the execution-normalized score function for admissible candidate nodes, and selects node $n_{\text{best}} = \arg\max_{n_k} S(j, n_k, t)$.
3. **Payload Migration**: Payload $c_j$ traverses network links, incurring propagation latency and link bandwidth queuing delay.
4. **Local OS Execution**: Job enters target node ready queue, is allocated physical RAM, executes on CPU cores via MLFQ, and logs completion telemetry.
