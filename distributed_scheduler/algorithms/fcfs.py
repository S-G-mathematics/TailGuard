"""
Global First-Come First-Served (FCFS) Distributed Scheduler.
Assigns jobs to source ingress node or first candidate node regardless of state.
"""

from typing import List
from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.simulator.process import Process
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator


class GlobalFCFSScheduler(BaseScheduler):
    """
    Global FCFS scheduler: Schedules job on source node where job arrived.
    """
    def __init__(self):
        super().__init__("Global_FCFS")

    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        # Default to process source node if available, else first candidate node
        for node in candidate_nodes:
            if node.node_id == process.source_node_id:
                return node.node_id
        return candidate_nodes[0].node_id if candidate_nodes else process.source_node_id
