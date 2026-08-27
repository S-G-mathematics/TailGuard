"""
Global Round-Robin Distributed Scheduler.
Cyclically assigns incoming processes across cluster nodes.
"""

from typing import List
from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.simulator.process import Process
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator


class GlobalRoundRobinScheduler(BaseScheduler):
    """
    Global Round-Robin scheduler: Cyclic distribution without resource inspection.
    """
    def __init__(self):
        super().__init__("Global_Round_Robin")
        self.current_index: int = 0

    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        if not candidate_nodes:
            return process.source_node_id

        selected_node = candidate_nodes[self.current_index % len(candidate_nodes)]
        self.current_index = (self.current_index + 1) % len(candidate_nodes)
        return selected_node.node_id
