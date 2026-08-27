"""
Hyperparameter Grid Search Optimization Engine.

Performs systematic 4-dimensional weight simplex grid search [w_cpu, w_mem, w_net, w_queue]
to optimize multi-objective scheduling loss across synthetic and real-world trace workloads.
"""

import copy
import simpy
import numpy as np
from typing import List, Dict, Tuple, Any

from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator
from distributed_scheduler.simulator.engine import SimulationEngine
from distributed_scheduler.algorithms.latency_aware import LatencyAwareScheduler
from distributed_scheduler.workloads.generator import WorkloadGenerator
from distributed_scheduler.workloads.profiles import HFT_PROFILE, ML_PROFILE, CLOUD_PROFILE
from distributed_scheduler.workloads.trace_loader import load_spark_cluster_trace, load_openstack_cloud_trace


def generate_weight_simplex_grid(step: float = 0.10) -> List[List[float]]:
    """
    Generates combinations of 4D weight vectors [w1, w2, w3, w4] summing to 1.0.
    """
    grid = []
    steps = int(round(1.0 / step))
    for i in range(steps + 1):
        w1 = i * step
        for j in range(steps + 1 - i):
            w2 = j * step
            for k in range(steps + 1 - i - j):
                w3 = k * step
                w4 = round(1.0 - w1 - w2 - w3, 4)
                if w4 >= -1e-6:
                    w4 = max(0.0, w4)
                    grid.append([round(w1, 2), round(w2, 2), round(w3, 2), round(w4, 2)])
    return grid


def evaluate_weights_on_workload(
    weights: List[float],
    processes: List,
    duration_sec: float = 5.0,
    num_nodes: int = 4
) -> Tuple[float, Dict[str, Any]]:
    """
    Runs a simulation with LatencyAwareScheduler initialized with given weights.
    Returns composite loss score and metric summary.
    """
    node_ids = [f"node_{i}" for i in range(num_nodes)]
    fresh_processes = copy.deepcopy(processes)
    
    env = simpy.Environment()
    nodes = [Node(env, nid, num_cores=4, memory_mb=8192.0, cpu_scheduler_type="MLFQ") for nid in node_ids]
    network_sim = NetworkSimulator(env)
    for nid in node_ids:
        network_sim.add_node(nid)
    for i in range(num_nodes):
        for j in range(i + 1, num_nodes):
            network_sim.add_link(node_ids[i], node_ids[j], latency_ms=2.0, bandwidth_mbps=1000.0)

    # Initialize scheduler with candidate weights
    scheduler = LatencyAwareScheduler(adaptive_weights=False)
    # Dynamically inject weights
    scheduler._get_weights = lambda wtype: weights

    sim_engine = SimulationEngine(cluster_nodes=nodes, network_sim=network_sim, global_scheduler=scheduler, env=env)

    for proc in fresh_processes:
        def _make_scheduler_event(p):
            def _schedule_job_event():
                yield env.timeout(p.arrival_time)
                sim_engine.submit_job(p)
            return _schedule_job_event
        env.process(_make_scheduler_event(proc)())

    metrics_collector = sim_engine.run(until=duration_sec + 2.0)
    summary = metrics_collector.get_summary_dict(total_simulation_time=duration_sec)

    # Multi-objective loss function
    mean_lat_ms = summary["mean_turnaround_sec"] * 1000.0
    p99_lat_ms = summary["p99_turnaround_sec"] * 1000.0
    miss_rate_pct = summary["deadline_miss_rate_pct"]
    tp = summary["throughput_jobs_per_sec"]

    loss = mean_lat_ms + (2.0 * p99_lat_ms) + (100.0 * miss_rate_pct) - (0.5 * tp)
    return loss, summary


def run_hyperparameter_grid_search(processes: List, workload_name: str = "HFT", step: float = 0.20) -> Tuple[List[float], Dict[str, Any]]:
    """
    Executes grid search optimization over weight simplex to find best weights.
    """
    grid = generate_weight_simplex_grid(step=step)
    print(f"[Grid Search] Searching {len(grid)} candidate weight vectors for {workload_name}...")

    best_loss = float('inf')
    best_weights = grid[0]
    best_summary = None

    for weights in grid:
        loss, summary = evaluate_weights_on_workload(weights, processes, duration_sec=4.0)
        if loss < best_loss:
            best_loss = loss
            best_weights = weights
            best_summary = summary

    print(f"[Grid Search Optimized for {workload_name}]: Best Weights = {best_weights} (Loss = {best_loss:.2f})")
    return best_weights, best_summary


if __name__ == "__main__":
    node_ids = ["node_0", "node_1", "node_2", "node_3"]
    generator = WorkloadGenerator(seed=42)
    hft_procs = generator.generate_workload(HFT_PROFILE, duration_sec=4.0, cluster_node_ids=node_ids)
    
    best_w, summary = run_hyperparameter_grid_search(hft_procs, workload_name="HFT", step=0.25)
    print(f"Optimal HFT Weights: {best_w}")
