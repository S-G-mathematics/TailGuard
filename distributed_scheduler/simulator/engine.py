"""
Simulation Engine Core & Orchestrator.

Drives SimPy discrete-event simulation, connects Global Scheduling policies,
routes processes through network topologies to target Mini-OS Nodes,
and samples cluster telemetry.
"""

import simpy
from typing import Dict, List, Optional
import logging

from distributed_scheduler.simulator.process import Process, ProcessState
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator
from distributed_scheduler.simulator.metrics import MetricsCollector

logger = logging.getLogger(__name__)


class SimulationEngine:
    """
    Master cluster simulation environment.
    """
    def __init__(
        self,
        cluster_nodes: List[Node],
        network_sim: NetworkSimulator,
        global_scheduler,  # BaseScheduler subclass instance
        env: Optional[simpy.Environment] = None,
        sample_interval: float = 0.010 # 10ms telemetry polling
    ):
        self.env: simpy.Environment = env if env is not None else simpy.Environment()
        self.nodes: Dict[str, Node] = {n.node_id: n for n in cluster_nodes}
        self.network_sim: NetworkSimulator = network_sim
        self.global_scheduler = global_scheduler
        self.metrics_collector: MetricsCollector = MetricsCollector()
        self.sample_interval: float = sample_interval
        
        # Start periodic telemetry monitoring loop
        self.env.process(self._telemetry_monitoring_loop())

    def submit_job(self, process: Process):
        """
        Submits job arriving at system. Global scheduler decides placement node.
        """
        process.state = ProcessState.CREATED
        
        # Select target node via global scheduler policy
        target_node_id = self.global_scheduler.select_node(
            process=process,
            candidate_nodes=list(self.nodes.values()),
            network_sim=self.network_sim,
            current_time=self.env.now
        )
        
        process.assigned_node_id = target_node_id
        process.dispatch_time = self.env.now
        
        # Spawn network transmission and delivery task
        self.env.process(self._route_and_deliver_job(process, target_node_id))

    def _route_and_deliver_job(self, process: Process, target_node_id: str):
        """
        SimPy process routing job over network link to destination node.
        """
        src_node = process.source_node_id
        dst_node = target_node_id
        
        process.state = ProcessState.TRANSIENT
        process.network_start_time = self.env.now
        
        # Compute network transfer time
        net_delay = self.network_sim.get_transmission_delay(src_node, dst_node, process.comm_size)
        process.network_delay = net_delay
        
        if net_delay > 0:
            yield self.env.timeout(net_delay)
            
        process.network_delivered_time = self.env.now
        
        # Deliver job to target node mini-OS
        target_node = self.nodes[target_node_id]
        target_node.submit_process(process, self.metrics_collector)

    def _telemetry_monitoring_loop(self):
        """Periodically samples cluster resource metrics for plotting."""
        while True:
            for node_id, node in self.nodes.items():
                cpu_util = node.get_cpu_utilization()
                mem_util = node.memory_manager.utilization
                self.metrics_collector.log_node_utilization(
                    time=self.env.now,
                    node_id=node_id,
                    cpu_util=cpu_util,
                    mem_util=mem_util
                )
            yield self.env.timeout(self.sample_interval)

    def run(self, until: float) -> MetricsCollector:
        """Runs the simulation until specified simulation time."""
        self.env.run(until=until)
        return self.metrics_collector
