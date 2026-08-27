"""
Global Least-Loaded Distributed Scheduler.
Inspects CPU ready queue work / CPU utilization and assigns job to least loaded node.
"""

from typing import List
from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.simulator.process import Process
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator


class GlobalLeastLoadedScheduler(BaseScheduler):
    """
    Global Least-Loaded scheduler: Assigns to node with lowest CPU utilization / queue depth.
    """
    def __init__(self):
        super().__init__("Global_Least_Loaded")

    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        if not candidate_nodes:
            return process.source_node_id

        best_node = None
        min_load = float('inf')

        for node in candidate_nodes:
            # Check hard memory requirement
            if process.memory_req > node.memory_manager.free_mb:
                continue
                
            # Load metric = instantaneous CPU utilization + queue length factor
            load = node.get_cpu_utilization() + (node.cpu_scheduler.queue_length() * 0.1)
            if load < min_load:
                min_load = load
                best_node = node

        if best_node is not None:
            return best_node.node_id
            
        # Fallback if all nodes are memory constrained
        return candidate_nodes[0].node_id
