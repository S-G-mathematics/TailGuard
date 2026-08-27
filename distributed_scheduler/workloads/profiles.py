"""
Workload Specification Profiles.

Defines realistic workload characteristics for HFT, ML Compute, Cloud Mixed, and Mixed Financial scenarios.
Calibrated for operational stress testing (60%-90% load regimes).
"""

from dataclasses import dataclass
from typing import Tuple
from distributed_scheduler.simulator.process import WorkloadType


@dataclass
class WorkloadProfile:
    workload_type: WorkloadType
    arrival_rate_lambda: float       # Poisson arrival rate (jobs/sec)
    cpu_burst_range: Tuple[float, float] # (min_burst, max_burst) seconds
    memory_req_range: Tuple[float, float] # (min_mem, max_mem) MB
    priority_range: Tuple[int, int]    # (highest, lowest)
    deadline_factor_range: Tuple[float, float] # Multiplier relative to cpu_burst
    comm_size_range: Tuple[float, float] # (min_payload, max_payload) KB


HFT_PROFILE = WorkloadProfile(
    workload_type=WorkloadType.HFT,
    arrival_rate_lambda=500.0,             # High load stress (500 jobs/sec)
    cpu_burst_range=(0.001, 0.006),        # 1.0ms to 6.0ms burst
    memory_req_range=(64.0, 256.0),        # 64MB to 256MB
    priority_range=(0, 1),
    deadline_factor_range=(1.1, 2.2),      # Ultra-strict microsecond relative deadlines
    comm_size_range=(2.0, 15.0)            # 2KB to 15KB payloads
)

ML_PROFILE = WorkloadProfile(
    workload_type=WorkloadType.MACHINE_LEARNING,
    arrival_rate_lambda=35.0,              # High compute stress (35 jobs/sec)
    cpu_burst_range=(0.100, 0.600),        # 100ms to 600ms heavy burst
    memory_req_range=(1024.0, 4096.0),     # 1GB to 4GB RAM
    priority_range=(3, 5),
    deadline_factor_range=(2.0, 6.0),      # Moderate deadlines
    comm_size_range=(500.0, 4000.0)        # 500KB to 4MB payloads
)

CLOUD_PROFILE = WorkloadProfile(
    workload_type=WorkloadType.CLOUD_MIXED,
    arrival_rate_lambda=180.0,             # Dynamic cloud stress (180 jobs/sec)
    cpu_burst_range=(0.005, 0.080),        # 5ms to 80ms burst
    memory_req_range=(256.0, 1536.0),      # 256MB to 1.5GB RAM
    priority_range=(1, 5),
    deadline_factor_range=(1.5, 4.0),      # Mixed deadlines
    comm_size_range=(10.0, 300.0)          # 10KB to 300KB payloads
)

MIXED_FINANCIAL_PROFILE = WorkloadProfile(
    workload_type=WorkloadType.HFT,
    arrival_rate_lambda=400.0,             # Mixed HFT (70% order execution, 30% background analytics)
    cpu_burst_range=(0.001, 0.050),        # 1ms to 50ms burst
    memory_req_range=(64.0, 1024.0),       # 64MB to 1GB RAM
    priority_range=(0, 4),
    deadline_factor_range=(1.2, 4.0),      # Strict HFT & flexible analytics deadlines
    comm_size_range=(2.0, 100.0)           # 2KB to 100KB payloads
)
