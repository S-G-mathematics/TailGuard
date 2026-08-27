"""
Ablation Study Experiment Suite for TailGuard Scheduler.

Evaluates component contributions by systematically disabling:
1. Full TailGuard Model
2. Without Network Latency Penalty (-Network)
3. Without Queue Delay Estimator (-Queue)
4. Without Memory Headroom Check (-Memory)
5. Without Tail Risk Variance Penalty (-TailRisk)
"""

import copy
import simpy
import pandas as pd
from typing import Dict, Any, List

from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator
from distributed_scheduler.simulator.engine import SimulationEngine
from distributed_scheduler.algorithms.tailguard import TailGuardScheduler
from distributed_scheduler.workloads.generator import WorkloadGenerator
from distributed_scheduler.workloads.profiles import HFT_PROFILE


class AblationTailGuardScheduler(TailGuardScheduler):
    """
    TailGuard variant with specific feature ablation flags.
    """
    def __init__(self, name: str, enable_net: bool = True, enable_queue: bool = True, enable_mem: bool = True):
        super().__init__()
        self.name = name
        self.enable_net = enable_net
        self.enable_queue = enable_queue
        self.enable_mem = enable_mem

    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        if not candidate_nodes:
            return process.source_node_id

        best_node_id = candidate_nodes[0].node_id
        max_score = -float('inf')

        for node in candidate_nodes:
            score = self.compute_node_score(
                process, node, network_sim, current_time,
                enable_net=self.enable_net,
                enable_queue=self.enable_queue,
                enable_mem=self.enable_mem
            )
            if score > max_score:
                max_score = score
                best_node_id = node.node_id

        if max_score == -float('inf'):
            best_node_id = max(candidate_nodes, key=lambda n: n.memory_manager.free_mb).node_id

        return best_node_id


def run_ablation_study(duration_sec: float = 5.0) -> pd.DataFrame:
    """
    Runs ablation study experiments across feature variants.
    """
    node_ids = ["node_0", "node_1", "node_2", "node_3"]
    generator = WorkloadGenerator(seed=42)
    processes = generator.generate_workload(HFT_PROFILE, duration_sec=duration_sec, cluster_node_ids=node_ids)

    variants = [
        AblationTailGuardScheduler("Full_TailGuard", enable_net=True, enable_queue=True, enable_mem=True),
        AblationTailGuardScheduler("No_Network_Penalty", enable_net=False, enable_queue=True, enable_mem=True),
        AblationTailGuardScheduler("No_Queue_Estimator", enable_net=True, enable_queue=False, enable_mem=True),
        AblationTailGuardScheduler("No_Memory_Check", enable_net=True, enable_queue=True, enable_mem=False),
    ]

    ablation_records = []

    for variant in variants:
        fresh_processes = copy.deepcopy(processes)
        env = simpy.Environment()
        nodes = [Node(env, nid, num_cores=4, memory_mb=8192.0, cpu_scheduler_type="MLFQ") for nid in node_ids]
        network_sim = NetworkSimulator(env)
        for nid in node_ids:
            network_sim.add_node(nid)
        for i in range(len(node_ids)):
            for j in range(i + 1, len(node_ids)):
                network_sim.add_link(node_ids[i], node_ids[j], latency_ms=5.0, bandwidth_mbps=500.0)

        sim_engine = SimulationEngine(cluster_nodes=nodes, network_sim=network_sim, global_scheduler=variant, env=env)

        for proc in fresh_processes:
            def _make_scheduler_event(p):
                def _schedule_job_event():
                    yield env.timeout(p.arrival_time)
                    sim_engine.submit_job(p)
                return _schedule_job_event
            env.process(_make_scheduler_event(proc)())

        metrics_collector = sim_engine.run(until=duration_sec + 2.0)
        summary = metrics_collector.get_summary_dict(total_simulation_time=duration_sec)

        ablation_records.append({
            "Variant": variant.name.replace("_", " "),
            "Mean Latency (ms)": f"{summary['mean_turnaround_sec'] * 1000.0:.2f}",
            "P99 Tail Latency (ms)": f"{summary['p99_turnaround_sec'] * 1000.0:.2f}",
            "Throughput (j/s)": f"{summary['throughput_jobs_per_sec']:.1f}",
            "Deadline Miss Rate (%)": f"{summary['deadline_miss_rate_pct']:.1f}%",
        })

    df = pd.DataFrame(ablation_records)
    print("\n" + "=" * 70)
    print("TAILGUARD ABLATION STUDY RESULTS")
    print("=" * 70)
    print(df.to_string(index=False))
    return df


if __name__ == "__main__":
    run_ablation_study()
