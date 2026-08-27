"""
Workloads Package Initialization.
"""

from distributed_scheduler.workloads.profiles import WorkloadProfile, HFT_PROFILE, ML_PROFILE, CLOUD_PROFILE
from distributed_scheduler.workloads.generator import WorkloadGenerator

__all__ = [
    "WorkloadProfile",
    "HFT_PROFILE",
    "ML_PROFILE",
    "CLOUD_PROFILE",
    "WorkloadGenerator"
]
