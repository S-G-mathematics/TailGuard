"""
Proposed Algorithm: Latency-Aware Distributed OS Scheduler (Refined Execution-Normalized Score).

Mathematical Score Function:
S(j, n_k, t) = w_cpu * (1 - U_cpu) + w_mem * (1 - U_mem) 
             - w_net * (T_net / max(1e-5, tau_j)) 
             - w_queue * (Estimated_Queue_Delay / max(1e-5, tau_j))

Key Insight:
Normalizing network transfer latency against expected CPU burst duration (tau_j) ensures that:
1. For short HFT jobs (tau_j ~ 1ms), network delay penalty is high, keeping jobs local.
2. For long ML/Spark jobs (tau_j ~ 300ms), network delay penalty is negligible (~0.006),
   allowing the scheduler to aggressively offload heavy compute jobs to idle remote cores.
"""

from typing import List, Dict
import logging
from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.simulator.process import Process, WorkloadType
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator

logger = logging.getLogger(__name__)


class LatencyAwareScheduler(BaseScheduler):
    """
    Refined Latency-Aware Distributed Scheduler with Burst-Normalized Costing.
    """

    def __init__(self, adaptive_weights: bool = True):
        super().__init__("Latency_Aware")
        self.adaptive_weights: bool = adaptive_weights
        
        # Optimized Weight Profiles: [w_cpu, w_mem, w_net, w_queue]
        self.weight_profiles: Dict[WorkloadType, List[float]] = {
            WorkloadType.HFT: [0.20, 0.00, 0.60, 0.20],               # HFT: Network latency & queue penalty dominant
            WorkloadType.MACHINE_LEARNING: [0.45, 0.45, 0.05, 0.05],  # ML: CPU & RAM capacity dominant
            WorkloadType.CLOUD_MIXED: [0.25, 0.25, 0.25, 0.25],       # Cloud: Balanced
        }

    def _get_weights(self, workload_type: WorkloadType) -> List[float]:
        if self.adaptive_weights:
            return self.weight_profiles.get(workload_type, [0.25, 0.25, 0.25, 0.25])
        return [0.25, 0.25, 0.25, 0.25]

    def set_custom_weights(self, workload_type: WorkloadType, weights: List[float]):
        """Sets custom weight vector."""
        self.weight_profiles[workload_type] = weights

    def compute_node_score(
        self,
        process: Process,
        node: Node,
        network_sim: NetworkSimulator,
        current_time: float
    ) -> float:
        """
        Computes numerical utility score for scheduling process j on node n_k.
        """
        # Hard constraint filter: memory check
        if process.memory_req > node.memory_manager.free_mb:
            return -float('inf')

        w_cpu, w_mem, w_net, w_queue = self._get_weights(process.workload_type)

        # Resource availability ratios
        cpu_headroom = 1.0 - node.get_cpu_utilization()
        mem_headroom = 1.0 - node.memory_manager.utilization

        # Network transmission delay calculation
        net_delay = network_sim.get_transmission_delay(
            src=process.source_node_id,
            dst=node.node_id,
            payload_kb=process.comm_size
        )

        # Estimated node queuing delay
        queue_delay = node.estimate_queuing_delay(process)

        # Execution-relative normalization denominator
        exec_scale = max(1e-5, process.cpu_burst)

        # Execution-normalized penalty ratios
        net_penalty = net_delay / exec_scale
        queue_penalty = queue_delay / exec_scale

        # Multi-objective utility score
        score = (w_cpu * cpu_headroom) + (w_mem * mem_headroom) - (w_net * net_penalty) - (w_queue * queue_penalty)
        return score

    def select_node(
        self,
        process: Process,
        candidate_nodes: List[Node],
        network_sim: NetworkSimulator,
        current_time: float
    ) -> str:
        if not candidate_nodes:
            return process.source_node_id

        best_node_id = candidate_nodes[0].node_id
        max_score = -float('inf')

        for node in candidate_nodes:
            score = self.compute_node_score(process, node, network_sim, current_time)
            if score > max_score:
                max_score = score
                best_node_id = node.node_id

        # Fallback if all nodes are memory constrained
        if max_score == -float('inf'):
            best_node_id = max(candidate_nodes, key=lambda n: n.memory_manager.free_mb).node_id

        return best_node_id
