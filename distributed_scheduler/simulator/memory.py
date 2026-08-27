"""
Memory Management Simulation Module.

Simulates node-level physical memory allocation, memory pressure tracking,
allocations/releases, fragmentation metrics, and out-of-memory (OOM) wait queues.
"""

from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    Simulates node RAM allocation and memory management.
    """
    def __init__(self, capacity_mb: float, node_id: str = "node_0"):
        self.capacity_mb: float = float(capacity_mb)
        self.node_id: str = node_id
        self.used_mb: float = 0.0
        self.allocations: Dict[str, float] = {}  # process_id -> allocated_mb
        self.failed_allocations: int = 0
        self.total_allocations: int = 0
        self.peak_used_mb: float = 0.0

    @property
    def free_mb(self) -> float:
        """Returns currently available free memory in MB."""
        return max(0.0, self.capacity_mb - self.used_mb)

    @property
    def utilization(self) -> float:
        """Returns memory utilization ratio in [0.0, 1.0]."""
        if self.capacity_mb <= 0:
            return 0.0
        return self.used_mb / self.capacity_mb

    @property
    def memory_pressure(self) -> float:
        """Returns percentage of memory currently in use (0 to 100)."""
        return self.utilization * 100.0

    def allocate(self, process_id: str, amount_mb: float) -> bool:
        """
        Attempts to allocate contiguous memory for a process.
        
        Returns:
            True if allocation succeeds, False if out of memory.
        """
        self.total_allocations += 1
        if amount_mb <= self.free_mb:
            self.used_mb += amount_mb
            self.allocations[process_id] = amount_mb
            if self.used_mb > self.peak_used_mb:
                self.peak_used_mb = self.used_mb
            return True
        else:
            self.failed_allocations += 1
            return False

    def release(self, process_id: str) -> float:
        """
        Releases allocated memory for a completed or evicted process.
        
        Returns:
            The amount of memory (MB) freed.
        """
        if process_id in self.allocations:
            amount_mb = self.allocations.pop(process_id)
            self.used_mb = max(0.0, self.used_mb - amount_mb)
            return amount_mb
        return 0.0

    def is_allocated(self, process_id: str) -> bool:
        """Checks if a given process currently holds allocated memory."""
        return process_id in self.allocations

    def get_allocated(self, process_id: str) -> float:
        """Returns MB allocated to a specific process."""
        return self.allocations.get(process_id, 0.0)

    def reset_stats(self) -> None:
        """Resets tracking counters."""
        self.failed_allocations = 0
        self.total_allocations = 0
        self.peak_used_mb = self.used_mb
