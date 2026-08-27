"""
Metrics & Performance Evaluation Telemetry Collector.

Tracks process turnaround times, tail latencies (P95/P99), CPU/Memory utilization,
deadline miss rates, throughput, and context switch counts across simulation runs.
"""

from typing import List, Dict, Any
import numpy as np
import pandas as pd
from distributed_scheduler.simulator.process import Process, ProcessState


class MetricsCollector:
    """
    Central telemetry logging engine for simulation experiments.
    """
    def __init__(self):
        self.completed_processes: List[Process] = []
        self.failed_deadline_processes: List[Process] = []
        self.oom_failed_processes: List[Process] = []
        
        # Timeseries logs: list of dicts {"time": float, "node_id": str, "cpu_util": float, "mem_util": float}
        self.utilization_samples: List[Dict[str, Any]] = []

    def record_process_completion(self, process: Process) -> None:
        """Record completed process."""
        if process.state == ProcessState.COMPLETED:
            self.completed_processes.append(process)
            if not process.is_deadline_met:
                self.failed_deadline_processes.append(process)
        elif process.state == ProcessState.FAILED_DEADLINE:
            self.failed_deadline_processes.append(process)

    def record_oom_failure(self, process: Process) -> None:
        """Record out-of-memory failure."""
        self.oom_failed_processes.append(process)

    def log_node_utilization(self, time: float, node_id: str, cpu_util: float, mem_util: float) -> None:
        """Log periodic snapshot of node resource utilization."""
        self.utilization_samples.append({
            "time": time,
            "node_id": node_id,
            "cpu_util": cpu_util,
            "mem_util": mem_util
        })

    def get_summary_dict(self, total_simulation_time: float) -> Dict[str, Any]:
        """
        Computes quantitative performance metrics.
        """
        total_jobs = len(self.completed_processes) + len(self.failed_deadline_processes) + len(self.oom_failed_processes)
        
        turnaround_times = [p.total_turnaround_time for p in self.completed_processes if p.total_turnaround_time is not None]
        waiting_times = [p.waiting_time for p in self.completed_processes]
        network_delays = [p.network_delay for p in self.completed_processes]
        response_times = [p.response_time for p in self.completed_processes if p.response_time is not None]
        context_switches = sum(p.context_switches for p in self.completed_processes)

        mean_lat = float(np.mean(turnaround_times)) if turnaround_times else 0.0
        p50_lat = float(np.percentile(turnaround_times, 50)) if turnaround_times else 0.0
        p95_lat = float(np.percentile(turnaround_times, 95)) if turnaround_times else 0.0
        p99_lat = float(np.percentile(turnaround_times, 99)) if turnaround_times else 0.0

        deadline_miss_rate = (len(self.failed_deadline_processes) / total_jobs * 100.0) if total_jobs > 0 else 0.0
        throughput = len(self.completed_processes) / total_simulation_time if total_simulation_time > 0 else 0.0

        # Resource utilization
        util_df = pd.DataFrame(self.utilization_samples) if self.utilization_samples else pd.DataFrame()
        avg_cpu_util = float(util_df["cpu_util"].mean()) if not util_df.empty else 0.0
        avg_mem_util = float(util_df["mem_util"].mean()) if not util_df.empty else 0.0

        return {
            "total_jobs_submitted": total_jobs,
            "completed_jobs": len(self.completed_processes),
            "failed_deadline_jobs": len(self.failed_deadline_processes),
            "oom_failed_jobs": len(self.oom_failed_processes),
            "deadline_miss_rate_pct": deadline_miss_rate,
            "throughput_jobs_per_sec": throughput,
            "mean_turnaround_sec": mean_lat,
            "p50_turnaround_sec": p50_lat,
            "p95_turnaround_sec": p95_lat,
            "p99_turnaround_sec": p99_lat,
            "mean_waiting_time_sec": float(np.mean(waiting_times)) if waiting_times else 0.0,
            "mean_network_delay_sec": float(np.mean(network_delays)) if network_delays else 0.0,
            "mean_response_time_sec": float(np.mean(response_times)) if response_times else 0.0,
            "total_context_switches": context_switches,
            "cluster_avg_cpu_util": avg_cpu_util,
            "cluster_avg_mem_util": avg_mem_util,
        }

    def to_dataframe(self) -> pd.DataFrame:
        """Exports per-process completed records into DataFrame."""
        records = []
        for p in self.completed_processes:
            records.append({
                "process_id": p.process_id,
                "workload_type": p.workload_type.value,
                "arrival_time": p.arrival_time,
                "completion_time": p.completion_time,
                "turnaround_time": p.total_turnaround_time,
                "response_time": p.response_time,
                "waiting_time": p.waiting_time,
                "network_delay": p.network_delay,
                "cpu_burst": p.cpu_burst,
                "memory_req": p.memory_req,
                "priority": p.priority,
                "deadline": p.deadline,
                "deadline_met": p.is_deadline_met,
                "assigned_node": p.assigned_node_id,
                "context_switches": p.context_switches,
            })
        return pd.DataFrame(records)
