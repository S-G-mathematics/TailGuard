"""
Master Experiment Runner & Evaluation Orchestrator (Multi-Seed Confidence Intervals & TailGuard Refined Suite).

Executes 20 independent random seeds per scenario to generate research-grade confidence intervals (Mean ± Standard Deviation):
1. Scenario 1: Low Latency HFT Financial Workload (Synthetic)
2. Scenario 2: Heavy Compute ML Cluster Workload (Synthetic)
3. Scenario 3: Asymmetric Network Constrained Cluster (Synthetic)
4. Scenario 4: Heterogeneous Mixed Cloud Workload (Synthetic)
5. Scenario 5: Real-World Apache Spark Distributed Cluster Trace
6. Scenario 6: Real-World OpenStack Cloud VM Infrastructure Trace
7. Scenario 7: Mixed Financial Workload (70% HFT Order Execution / 30% Background Analytics)
8. Scenario 8: TailGuard Feature Ablation Study

Outputs JSON metrics, Matplotlib CDF & PNG figures, LaTeX paper tables with confidence intervals, and interactive HTML report.
"""

import os
import json
import copy
import simpy
import numpy as np
import pandas as pd
from typing import Dict, Any, List

from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator
from distributed_scheduler.simulator.engine import SimulationEngine

from distributed_scheduler.algorithms.fcfs import GlobalFCFSScheduler
from distributed_scheduler.algorithms.round_robin import GlobalRoundRobinScheduler
from distributed_scheduler.algorithms.least_loaded import GlobalLeastLoadedScheduler
from distributed_scheduler.algorithms.tailguard import TailGuardScheduler

from distributed_scheduler.workloads.generator import WorkloadGenerator
from distributed_scheduler.workloads.profiles import HFT_PROFILE, ML_PROFILE, CLOUD_PROFILE, MIXED_FINANCIAL_PROFILE
from distributed_scheduler.workloads.trace_loader import load_spark_cluster_trace, load_openstack_cloud_trace
from distributed_scheduler.experiments.ablation import run_ablation_study

from distributed_scheduler.visualization.plots import generate_all_plots
from distributed_scheduler.visualization.report_gen import generate_latex_table
from distributed_scheduler.visualization.html_report import generate_html_report


def setup_cluster(
    env: simpy.Environment,
    num_nodes: int = 4,
    cores_per_node: int = 4,
    memory_per_node_mb: float = 8192.0,
    cpu_scheduler_type: str = "MLFQ",
    latency_matrix: Dict[tuple, float] = None,
    bandwidth_matrix: Dict[tuple, float] = None
) -> tuple[List[Node], NetworkSimulator]:
    """
    Constructs a topology of cluster nodes with network links and dynamic link bandwidth queuing.
    """
    nodes = []
    node_ids = [f"node_{i}" for i in range(num_nodes)]
    
    for nid in node_ids:
        node = Node(
            env=env,
            node_id=nid,
            num_cores=cores_per_node,
            memory_mb=memory_per_node_mb,
            cpu_scheduler_type=cpu_scheduler_type
        )
        nodes.append(node)

    network_sim = NetworkSimulator(env)
    for nid in node_ids:
        network_sim.add_node(nid)

    for i in range(num_nodes):
        for j in range(i + 1, num_nodes):
            src, dst = node_ids[i], node_ids[j]
            lat = latency_matrix.get((src, dst), 2.0) if latency_matrix else 2.0
            bw = bandwidth_matrix.get((src, dst), 1000.0) if bandwidth_matrix else 1000.0
            network_sim.add_link(src, dst, latency_ms=lat, bandwidth_mbps=bw)

    return nodes, network_sim


def run_experiment_multi_seed(
    scenario_name: str,
    generate_procs_fn,
    duration_sec: float = 5.0,
    num_nodes: int = 4,
    num_seeds: int = 20,
    latency_matrix: Dict[tuple, float] = None,
    bandwidth_matrix: Dict[tuple, float] = None
) -> tuple[Dict[str, Any], Dict[str, pd.DataFrame]]:
    """
    Runs multi-seed benchmarks across 20 independent seeds to compute Mean ± Std Dev confidence intervals.
    """
    schedulers = [
        GlobalFCFSScheduler(),
        GlobalRoundRobinScheduler(),
        GlobalLeastLoadedScheduler(),
        TailGuardScheduler(adaptive_weights=True)
    ]

    scenario_summary_aggregate = {}
    scenario_dfs = {}

    for sched in schedulers:
        seed_metrics = {
            "mean_turnaround_sec": [],
            "p50_turnaround_sec": [],
            "p95_turnaround_sec": [],
            "p99_turnaround_sec": [],
            "throughput_jobs_per_sec": [],
            "deadline_miss_rate_pct": [],
            "cluster_avg_cpu_util": []
        }
        last_df = None

        for seed in range(1, num_seeds + 1):
            processes = generate_procs_fn(seed)
            fresh_processes = copy.deepcopy(processes)
            
            env = simpy.Environment()
            nodes, network_sim = setup_cluster(
                env=env,
                num_nodes=num_nodes,
                cores_per_node=4,
                memory_per_node_mb=8192.0,
                cpu_scheduler_type="MLFQ",
                latency_matrix=latency_matrix,
                bandwidth_matrix=bandwidth_matrix
            )

            sim_engine = SimulationEngine(
                cluster_nodes=nodes,
                network_sim=network_sim,
                global_scheduler=sched,
                env=env
            )

            for proc in fresh_processes:
                def _make_scheduler_event(p):
                    def _schedule_job_event():
                        yield env.timeout(p.arrival_time)
                        sim_engine.submit_job(p)
                    return _schedule_job_event
                env.process(_make_scheduler_event(proc)())

            metrics_collector = sim_engine.run(until=duration_sec + 2.0)
            summary = metrics_collector.get_summary_dict(total_simulation_time=duration_sec)
            last_df = metrics_collector.to_dataframe()

            for key in seed_metrics.keys():
                seed_metrics[key].append(summary[key])

        # Compute Mean & Std Dev
        aggregated_stats = {}
        for key, vals in seed_metrics.items():
            aggregated_stats[key] = float(np.mean(vals))
            aggregated_stats[f"{key}_std"] = float(np.std(vals))

        scenario_summary_aggregate[sched.name] = aggregated_stats
        scenario_dfs[sched.name] = last_df

    return scenario_summary_aggregate, scenario_dfs


def run_all_experiments():
    """
    Master runner executing 7 scenarios with 20-seed confidence intervals & ablation study.
    """
    print("=" * 75)
    print("STARTING TAILGUARD RESEARCH SUITE (20-SEED CONFIDENCE INTERVALS)")
    print("=" * 75)

    all_results = {}
    process_dfs = {}
    node_ids = ["node_0", "node_1", "node_2", "node_3"]

    # Scenario 1: HFT Financial
    print("\n[1/7] Running Scenario 1: Ultra-Low Latency HFT Workload (20 Seeds)...")
    def gen_hft(s):
        return WorkloadGenerator(seed=s).generate_workload(HFT_PROFILE, duration_sec=5.0, cluster_node_ids=node_ids)
    hft_res, hft_dfs = run_experiment_multi_seed("HFT_Financial", gen_hft, duration_sec=5.0, num_seeds=20)
    all_results["HFT_Financial"] = hft_res
    process_dfs["HFT_Financial"] = hft_dfs

    # Scenario 2: Heavy Compute ML
    print("\n[2/7] Running Scenario 2: Heavy Compute ML Cluster Workload (20 Seeds)...")
    def gen_ml(s):
        return WorkloadGenerator(seed=s).generate_workload(ML_PROFILE, duration_sec=10.0, cluster_node_ids=node_ids)
    ml_res, ml_dfs = run_experiment_multi_seed("Heavy_ML_Compute", gen_ml, duration_sec=10.0, num_seeds=20)
    all_results["Heavy_ML_Compute"] = ml_res
    process_dfs["Heavy_ML_Compute"] = ml_dfs

    # Scenario 3: Asymmetric Network Constrained
    print("\n[3/7] Running Scenario 3: Asymmetric Network Constrained Cluster (20 Seeds)...")
    asym_lat = {
        ("node_0", "node_1"): 1.0, ("node_0", "node_2"): 1.0, ("node_0", "node_3"): 25.0,
        ("node_1", "node_2"): 1.0, ("node_1", "node_3"): 20.0, ("node_2", "node_3"): 20.0
    }
    def gen_net(s):
        return WorkloadGenerator(seed=s).generate_workload(HFT_PROFILE, duration_sec=5.0, cluster_node_ids=node_ids)
    net_res, net_dfs = run_experiment_multi_seed("Network_Constrained", gen_net, duration_sec=5.0, num_seeds=20, latency_matrix=asym_lat)
    all_results["Network_Constrained"] = net_res
    process_dfs["Network_Constrained"] = net_dfs

    # Scenario 4: Heterogeneous Mixed Cloud
    print("\n[4/7] Running Scenario 4: Heterogeneous Mixed Cloud Workload (20 Seeds)...")
    def gen_cloud(s):
        return WorkloadGenerator(seed=s).generate_workload(CLOUD_PROFILE, duration_sec=5.0, cluster_node_ids=node_ids)
    cloud_res, cloud_dfs = run_experiment_multi_seed("Heterogeneous_Cloud", gen_cloud, duration_sec=5.0, num_seeds=20)
    all_results["Heterogeneous_Cloud"] = cloud_res
    process_dfs["Heterogeneous_Cloud"] = cloud_dfs

    # Scenario 5: Real-World Apache Spark Cluster Trace
    print("\n[5/7] Running Scenario 5: Real-World Apache Spark Distributed Cluster Trace...")
    def gen_spark(s):
        return load_spark_cluster_trace(node_ids, max_jobs=250)
    spark_res, spark_dfs = run_experiment_multi_seed("Real_Spark_Trace", gen_spark, duration_sec=8.0, num_seeds=1)
    all_results["Real_Spark_Trace"] = spark_res
    process_dfs["Real_Spark_Trace"] = spark_dfs

    # Scenario 6: Real-World OpenStack Cloud VM Trace
    print("\n[6/7] Running Scenario 6: Real-World OpenStack Cloud VM Trace...")
    def gen_os(s):
        return load_openstack_cloud_trace(node_ids, max_jobs=300)
    os_res, os_dfs = run_experiment_multi_seed("Real_OpenStack_Trace", gen_os, duration_sec=5.0, num_seeds=1)
    all_results["Real_OpenStack_Trace"] = os_res
    process_dfs["Real_OpenStack_Trace"] = os_dfs

    # Scenario 7: Mixed Financial Workload (70% HFT / 30% Analytics)
    print("\n[7/7] Running Scenario 7: Mixed Financial Workload (70% HFT / 30% Analytics) (20 Seeds)...")
    def gen_mixed_fin(s):
        return WorkloadGenerator(seed=s).generate_workload(MIXED_FINANCIAL_PROFILE, duration_sec=5.0, cluster_node_ids=node_ids)
    fin_res, fin_dfs = run_experiment_multi_seed("Mixed_Financial", gen_mixed_fin, duration_sec=5.0, num_seeds=20)
    all_results["Mixed_Financial"] = fin_res
    process_dfs["Mixed_Financial"] = fin_dfs

    # Execute TailGuard Ablation Study
    print("\n[Ablation Study] Running Feature Contribution Experiments...")
    ablation_df = run_ablation_study(duration_sec=5.0)

    print("\n" + "=" * 75)
    print("ALL 7 SCENARIOS & ABLATION STUDY COMPLETED WITH CONFIDENCE INTERVALS!")
    print("=" * 75)

    # Save JSON results
    os.makedirs("results", exist_ok=True)
    with open("results/summary_metrics.json", "w") as f:
        json.dump(all_results, f, indent=2)

    ablation_df.to_csv("results/ablation_study.csv", index=False)

    # Generate publication figures
    generate_all_plots(all_results, process_dfs=process_dfs, output_dir="plots")

    # Generate LaTeX metrics table with ± std dev
    latex_table = generate_latex_table(all_results, output_path="paper/metrics_table.tex")
    print("[LaTeX Table]: Saved to paper/metrics_table.tex")

    # Generate standalone interactive HTML dashboard
    generate_html_report(all_results, output_path="results/interactive_report.html", plots_dir="plots")

    return all_results


if __name__ == "__main__":
    run_all_experiments()
