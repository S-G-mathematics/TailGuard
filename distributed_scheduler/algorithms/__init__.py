"""
Algorithms Package Initialization.
"""

from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.algorithms.fcfs import GlobalFCFSScheduler
from distributed_scheduler.algorithms.round_robin import GlobalRoundRobinScheduler
from distributed_scheduler.algorithms.least_loaded import GlobalLeastLoadedScheduler
from distributed_scheduler.algorithms.latency_aware import LatencyAwareScheduler
from distributed_scheduler.algorithms.tailguard import TailGuardScheduler

__all__ = [
    "BaseScheduler",
    "GlobalFCFSScheduler",
    "GlobalRoundRobinScheduler",
    "GlobalLeastLoadedScheduler",
    "LatencyAwareScheduler",
    "TailGuardScheduler"
]
