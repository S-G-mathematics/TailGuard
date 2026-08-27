"""
eBPF-Inspired Kernel Telemetry Collector.

Simulates low-latency in-kernel state monitoring (mimicking eBPF sched_ext maps).
Collects instantaneous CPU utilization, memory pressure, DSQ ready queue length,
and link round-trip time (RTT) directly from node kernel state.
"""

from typing import Dict, Any
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator


class EBPFKernelTelemetry:
    """
    Simulates eBPF BPF_MAP_TYPE_ARRAY ring buffer telemetry.
    """
    def __init__(self, node: Node, network_sim: NetworkSimulator):
        self.node: Node = node
        self.network_sim: NetworkSimulator = network_sim

    def sample_map_entry(self, current_time: float) -> Dict[str, Any]:
        """
        Samples simulated eBPF map entry struct node_telemetry.
        """
        return {
            "node_id": self.node.node_id,
            "timestamp_ns": int(current_time * 1e9),
            "cpu_util_q8": int(self.node.get_cpu_utilization() * 256.0), # Fixed-point Q8
            "free_mem_mb": self.node.memory_manager.free_mb,
            "queue_depth": self.node.cpu_scheduler.queue_length(),
            "active_cores_busy": self.node.cpu_resource.count,
        }
