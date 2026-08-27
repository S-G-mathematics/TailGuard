"""
Abstract Base Class for Global Distributed Schedulers.
"""

from abc import ABC, abstractmethod
from typing import List
from distributed_scheduler.simulator.process import Process
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator


class BaseScheduler(ABC):
    """
    Abstract Interface for Distributed Placement Algorithms.
    """
    def __init__(self, name: str):
        self.name: str = name

    @abstractmethod
    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        """
        Selects target node ID where job process should be routed and executed.
        
        Args:
            process: The job process to schedule.
            candidate_nodes: List of available Node objects in cluster.
            network_sim: Topology & link latency modeler.
            current_time: Instantaneous simulation time.
            
        Returns:
            Target node_id string.
        """
        pass
