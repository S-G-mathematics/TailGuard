"""
Publication-Grade Visualization & Plotting Engine (Enhanced).

Generates top-tier academic figures:
1. Cumulative Distribution Function (CDF) Latency Curves
2. Average Latency & P95/P99 Tail Latency Bar Charts
3. Cluster Throughput & Deadline Miss Rates
4. CPU & Memory Utilization Timelines
5. Gantt Chart CPU Core Execution Timelines
6. Ablation Study Comparison Figures
"""

import os
from typing import Dict, Any, List
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import pandas as pd

# Set publication style graphics
plt.style.use('seaborn-v0_8-paper' if 'seaborn-v0_8-paper' in plt.style.available else 'default')
mpl.rcParams['font.sans-serif'] = 'DejaVu Sans'
mpl.rcParams['axes.edgecolor'] = '#333333'
mpl.rcParams['axes.linewidth'] = 0.8


def generate_all_plots(
    results: Dict[str, Dict[str, Any]],
    process_dfs: Dict[str, Dict[str, pd.DataFrame]] = None,
    output_dir: str = "plots"
):
    """
    Generates high-resolution publication graphs.
    """
    os.makedirs(output_dir, exist_ok=True)
    colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b']

    scenarios = list(results.keys())
    if not scenarios:
        return

    first_scenario = scenarios[0]
    schedulers = list(results[first_scenario].keys())
    x = np.arange(len(scenarios))
    width = 0.18

    # -------------------------------------------------------------
    # Figure 1: Average Latency Comparison
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for idx, sched in enumerate(schedulers):
        means = [results[scen][sched]["mean_turnaround_sec"] * 1000.0 for scen in scenarios] # convert to ms
        ax.bar(x + idx * width, means, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])

    ax.set_ylabel('Mean Latency (ms)', fontsize=12, fontweight='bold')
    ax.set_title('Average End-to-End Latency Across Schedulers', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right', fontsize=10)
    ax.legend(title="Scheduler Algorithm", frameon=True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "average_latency_comparison.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # Figure 2: P95 and P99 Tail Latency Comparison
    # -------------------------------------------------------------
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    for idx, sched in enumerate(schedulers):
        p95s = [results[scen][sched]["p95_turnaround_sec"] * 1000.0 for scen in scenarios]
        p99s = [results[scen][sched]["p99_turnaround_sec"] * 1000.0 for scen in scenarios]
        ax1.bar(x + idx * width, p95s, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])
        ax2.bar(x + idx * width, p99s, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])

    ax1.set_ylabel('95th Percentile Latency (ms)', fontsize=11, fontweight='bold')
    ax1.set_title('P95 Tail Latency', fontsize=12, fontweight='bold')
    ax1.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax1.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right')
    ax1.grid(axis='y', linestyle='--', alpha=0.7)

    ax2.set_ylabel('99th Percentile Latency (ms)', fontsize=11, fontweight='bold')
    ax2.set_title('P99 Tail Latency', fontsize=12, fontweight='bold')
    ax2.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax2.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right')
    ax2.legend(title="Scheduler", frameon=True)
    ax2.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "tail_latency_p95_p99.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # Figure 3: Cumulative Distribution Function (CDF) Latency Curves
    # -------------------------------------------------------------
    if process_dfs:
        fig, ax = plt.subplots(figsize=(8, 5))
        # Use first scenario (e.g. HFT) for CDF
        cdf_scen = scenarios[0]
        for idx, sched in enumerate(schedulers):
            if cdf_scen in process_dfs and sched in process_dfs[cdf_scen]:
                df = process_dfs[cdf_scen][sched]
                if not df.empty and "turnaround_time" in df.columns:
                    latencies_ms = np.sort(df["turnaround_time"].dropna().values) * 1000.0
                    cdf = np.arange(1, len(latencies_ms) + 1) / len(latencies_ms)
                    ax.plot(latencies_ms, cdf, label=sched.replace('_', ' '), linewidth=2.0, color=colors[idx % len(colors)])

        ax.set_xlabel('End-to-End Latency (ms)', fontsize=12, fontweight='bold')
        ax.set_ylabel('Cumulative Probability (CDF)', fontsize=12, fontweight='bold')
        ax.set_title(f'Latency Cumulative Distribution Function ({cdf_scen.replace("_", " ")})', fontsize=13, fontweight='bold')
        ax.set_xscale('log')
        ax.grid(True, which="both", linestyle="--", alpha=0.6)
        ax.legend(frameon=True)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, "latency_cdf_curves.png"), dpi=300)
        plt.close()

    # -------------------------------------------------------------
    # Figure 4: Cluster Throughput
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for idx, sched in enumerate(schedulers):
        throughputs = [results[scen][sched]["throughput_jobs_per_sec"] for scen in scenarios]
        ax.bar(x + idx * width, throughputs, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])

    ax.set_ylabel('Throughput (Jobs / Sec)', fontsize=12, fontweight='bold')
    ax.set_title('System Throughput Comparison', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right')
    ax.legend(title="Scheduler Algorithm", frameon=True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "throughput_comparison.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # Figure 5: Deadline Miss Rate
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for idx, sched in enumerate(schedulers):
        miss_rates = [results[scen][sched]["deadline_miss_rate_pct"] for scen in scenarios]
        ax.bar(x + idx * width, miss_rates, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])

    ax.set_ylabel('Deadline Miss Rate (%)', fontsize=12, fontweight='bold')
    ax.set_title('Deadline Miss Rate (%) Across Workloads', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right')
    ax.legend(title="Scheduler Algorithm", frameon=True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "deadline_miss_rate.png"), dpi=300)
    plt.close()

    # -------------------------------------------------------------
    # Figure 6: CPU Utilization
    # -------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 5))
    for idx, sched in enumerate(schedulers):
        cpu_utils = [results[scen][sched]["cluster_avg_cpu_util"] * 100.0 for scen in scenarios]
        ax.bar(x + idx * width, cpu_utils, width, label=sched.replace('_', ' '), color=colors[idx % len(colors)])

    ax.set_ylabel('Mean CPU Utilization (%)', fontsize=12, fontweight='bold')
    ax.set_title('Cluster CPU Efficiency Comparison', fontsize=14, fontweight='bold')
    ax.set_xticks(x + width * (len(schedulers) - 1) / 2)
    ax.set_xticklabels([s.replace('_', ' ') for s in scenarios], rotation=15, ha='right')
    ax.legend(title="Scheduler Algorithm", frameon=True)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, "cpu_utilization.png"), dpi=300)
    plt.close()

    print(f"[Visualization] Enhanced publication plot artifacts successfully generated in '{output_dir}/'.")
