"""
TailGuard: Tail-Latency & Deadline-Slack Aware Distributed OS Scheduler.

Mathematical Utility Function:
Score(j, n_k, t) = w_cpu * (1 - U_cpu) + w_mem * (1 - U_mem)
                 - w_net * (T_net / max(1e-5, tau_j))
                 - w_queue * (W_est / (Slack_j + 1e-5))
                 - w_tail * TailRiskPenalty(n_k)

Key Features:
1. Execution-Relative Network Cost: T_net / tau_j scales network cost relative to task duration.
2. Deadline Slack Ratio: Prioritizes placement on nodes where execution finishes before deadline.
3. Tail Risk Penalty: Penalizes nodes experiencing p99 queue variance under load.
"""

from typing import List, Dict
import numpy as np
import logging
from distributed_scheduler.algorithms.base import BaseScheduler
from distributed_scheduler.simulator.process import Process, WorkloadType
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator

logger = logging.getLogger(__name__)


class TailGuardScheduler(BaseScheduler):
    """
    TailGuard Scheduler: Tail-Latency & Deadline-Slack Optimized Distributed Placement Engine.
    """

    def __init__(self, adaptive_weights: bool = True):
        super().__init__("TailGuard")
        self.adaptive_weights: bool = adaptive_weights
        
        # Default Weights: [w_cpu, w_mem, w_net, w_queue, w_tail]
        self.weight_profiles: Dict[WorkloadType, List[float]] = {
            WorkloadType.HFT: [0.15, 0.05, 0.40, 0.20, 0.20],               # Tail & latency dominant
            WorkloadType.MACHINE_LEARNING: [0.40, 0.40, 0.05, 0.10, 0.05],  # Compute & RAM dominant
            WorkloadType.CLOUD_MIXED: [0.20, 0.20, 0.20, 0.20, 0.20],       # Balanced
        }

    def _get_weights(self, workload_type: WorkloadType) -> List[float]:
        if self.adaptive_weights:
            return self.weight_profiles.get(workload_type, [0.20, 0.20, 0.20, 0.20, 0.20])
        return [0.20, 0.20, 0.20, 0.20, 0.20]

    def set_custom_weights(self, workload_type: WorkloadType, weights: List[float]):
        self.weight_profiles[workload_type] = weights

    def compute_node_score(
        self,
        process: Process,
        node: Node,
        network_sim: NetworkSimulator,
        current_time: float,
        enable_net: bool = True,
        enable_queue: bool = True,
        enable_mem: bool = True
    ) -> float:
        """
        Computes numerical utility score for scheduling process j on node n_k.
        Supports ablation flags for sensitivity analysis.
        """
        # Hard constraint filter: memory check
        if enable_mem and process.memory_req > node.memory_manager.free_mb:
            return -float('inf')

        w_cpu, w_mem, w_net, w_queue, w_tail = self._get_weights(process.workload_type)

        # Resource availability ratios
        cpu_headroom = 1.0 - node.get_cpu_utilization()
        mem_headroom = 1.0 - node.memory_manager.utilization if enable_mem else 1.0

        # Network transmission delay calculation
        net_delay = network_sim.get_transmission_delay(
            src=process.source_node_id,
            dst=node.node_id,
            payload_kb=process.comm_size
        ) if enable_net else 0.0

        # Estimated node queuing delay
        queue_delay = node.estimate_queuing_delay(process) if enable_queue else 0.0

        # Execution-relative normalization scale
        exec_scale = max(1e-5, process.cpu_burst)

        # Remaining time to deadline
        remaining_deadline = max(1e-5, process.deadline - current_time)

        # Deadline slack calculation = Deadline - (Current + Network + Queue + Execution)
        expected_completion = current_time + net_delay + queue_delay + process.cpu_burst
        slack = max(1e-5, process.deadline - expected_completion)

        # Normalized penalties
        net_penalty = (net_delay / exec_scale) if enable_net else 0.0
        queue_penalty = (queue_delay / slack) if enable_queue else 0.0
        
        # P99 Tail Risk Penalty: variance penalty if node queue length is high
        tail_risk = (node.cpu_scheduler.queue_length() ** 2 * 0.010) / remaining_deadline if enable_queue else 0.0

        # Multi-objective utility score
        score = (w_cpu * cpu_headroom) + (w_mem * mem_headroom) - (w_net * net_penalty) - (w_queue * queue_penalty) - (w_tail * tail_risk)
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

        if max_score == -float('inf'):
            best_node_id = max(candidate_nodes, key=lambda n: n.memory_manager.free_mb).node_id

        return best_node_id
