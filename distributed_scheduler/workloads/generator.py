"""
Stochastic Workload Generator Engine.

Generates reproducible streams of Process objects following Poisson point processes,
Log-Normal/Uniform CPU bursts, memory footprints, and deadline bounds across cluster nodes.
"""

from typing import List
import numpy as np

from distributed_scheduler.simulator.process import Process, WorkloadType
from distributed_scheduler.workloads.profiles import WorkloadProfile, HFT_PROFILE, ML_PROFILE, CLOUD_PROFILE


class WorkloadGenerator:
    """
    Generates synthetic workload job traces.
    """
    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)

    def generate_workload(
        self,
        profile: WorkloadProfile,
        duration_sec: float,
        cluster_node_ids: List[str]
    ) -> List[Process]:
        """
        Generates a sequence of processes for a given simulation duration.
        """
        processes: List[Process] = []
        current_time = 0.0
        job_counter = 0

        # Mean inter-arrival time = 1 / lambda
        mean_inter_arrival = 1.0 / profile.arrival_rate_lambda if profile.arrival_rate_lambda > 0 else 0.1

        while current_time < duration_sec:
            # Poisson arrival interval (exponentially distributed)
            inter_arrival = self.rng.exponential(mean_inter_arrival)
            current_time += inter_arrival
            if current_time >= duration_sec:
                break

            job_counter += 1
            pid = f"{profile.workload_type.value}_{job_counter:05d}"
            
            # Stochastic CPU burst
            cpu_burst = float(self.rng.uniform(profile.cpu_burst_range[0], profile.cpu_burst_range[1]))
            
            # Stochastic Memory Requirement
            memory_req = float(self.rng.uniform(profile.memory_req_range[0], profile.memory_req_range[1]))
            
            # Priority
            priority = int(self.rng.integers(profile.priority_range[0], profile.priority_range[1] + 1))
            
            # Deadline = arrival_time + (cpu_burst * deadline_factor)
            deadline_factor = float(self.rng.uniform(profile.deadline_factor_range[0], profile.deadline_factor_range[1]))
            deadline = current_time + (cpu_burst * deadline_factor)
            
            # Communication Size
            comm_size = float(self.rng.uniform(profile.comm_size_range[0], profile.comm_size_range[1]))
            
            # Random source ingress node
            source_node_id = str(self.rng.choice(cluster_node_ids))

            proc = Process(
                process_id=pid,
                arrival_time=current_time,
                cpu_burst=cpu_burst,
                memory_req=memory_req,
                priority=priority,
                deadline=deadline,
                comm_size=comm_size,
                workload_type=profile.workload_type,
                source_node_id=source_node_id
            )
            processes.append(proc)

        return processes
