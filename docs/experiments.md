# TailGuard Experimental Methodology & Benchmark Specifications

## 1. Overview of Experimental Setup
The TailGuard evaluation suite executes workload streams across 7 scenarios evaluated over 20 independent random seeds ($\mu \pm \sigma$).

---

## 2. Workload Scenario Specifications

1. **Scenario 1: Ultra-Low Latency HFT Workload (Synthetic)**
   - High Poisson arrival rate ($\lambda = 500\text{ jobs/s}$).
   - CPU burst: $1.0\text{ms} - 6.0\text{ms}$.
   - Relative deadlines: $1.1\times - 2.2\times$ burst time.
   - Payloads: $2\text{KB} - 15\text{KB}$.

2. **Scenario 2: Heavy Compute ML Workload (Synthetic)**
   - Arrival rate: $\lambda = 35\text{ jobs/s}$.
   - CPU burst: $100\text{ms} - 600\text{ms}$.
   - Memory footprints: $1\text{GB} - 4\text{GB}$ RAM.
   - Payloads: $500\text{KB} - 4\text{MB}$.

3. **Scenario 3: Asymmetric Network Constrained Topology (Synthetic)**
   - Asymmetric link latencies ($1\text{ms}$ intra-rack vs $25\text{ms}$ cross-rack bottleneck links).
   - Dynamic link bandwidth queuing under contention.

4. **Scenario 4: Heterogeneous Mixed Cloud Workload (Synthetic)**
   - Stochastic mixture of short, medium, and long jobs ($\lambda = 180\text{ jobs/s}$).

5. **Scenario 5: Real-World Apache Spark Cluster Trace**
   - Authentic task logs parsed from LogPAI benchmark suite (`data/Spark_2k.log`).

6. **Scenario 6: Real-World OpenStack Cloud VM Trace**
   - Authentic infrastructure virtualization logs parsed from LogPAI suite (`data/OpenStack_2k.log`).

7. **Scenario 7: Mixed Financial Workload (70% HFT Order Execution / 30% Analytics)**
   - 70% high-priority microsecond HFT order execution jobs.
   - 30% background risk analytics jobs.

---

## 3. Evaluation Metrics
- **Mean Turnaround Latency (ms)**: Average time from job submission to completion.
- **Tail Latency ($p_{95}, p_{99}$ ms)**: 95th and 99th percentile turnaround times.
- **System Throughput (jobs/sec)**: Completed jobs per second.
- **Deadline Miss Rate (%)**: Percentage of completed or dropped jobs exceeding deadline $d_j$.
- **CPU & Memory Utilization (%)**: Average cluster-wide resource utilization.
