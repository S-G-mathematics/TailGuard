"""
Unit Tests for Global Placement Algorithms.
"""

import pytest
import simpy
from distributed_scheduler.simulator.process import Process, WorkloadType
from distributed_scheduler.simulator.node import Node
from distributed_scheduler.simulator.network import NetworkSimulator
from distributed_scheduler.algorithms.fcfs import GlobalFCFSScheduler
from distributed_scheduler.algorithms.round_robin import GlobalRoundRobinScheduler
from distributed_scheduler.algorithms.least_loaded import GlobalLeastLoadedScheduler
from distributed_scheduler.algorithms.latency_aware import LatencyAwareScheduler


def test_algorithm_selection():
    env = simpy.Environment()
    n0 = Node(env, "node_0", num_cores=4, memory_mb=8192.0)
    n1 = Node(env, "node_1", num_cores=4, memory_mb=8192.0)
    nodes = [n0, n1]
    
    net = NetworkSimulator(env)
    net.add_node("node_0")
    net.add_node("node_1")
    net.add_link("node_0", "node_1", latency_ms=10.0, bandwidth_mbps=100.0)
    
    p = Process("p1", 0.0, 0.01, 128.0, 1, 0.10, 5.0, WorkloadType.HFT, "node_0")
    
    # Test FCFS
    fcfs = GlobalFCFSScheduler()
    assert fcfs.select_node(p, nodes, net, 0.0) == "node_0"
    
    # Test Round Robin
    rr = GlobalRoundRobinScheduler()
    target_1 = rr.select_node(p, nodes, net, 0.0)
    target_2 = rr.select_node(p, nodes, net, 0.0)
    assert target_1 != target_2
    
    # Test Latency Aware
    lat_aware = LatencyAwareScheduler()
    best_target = lat_aware.select_node(p, nodes, net, 0.0)
    # Node 0 has 0ms network latency vs Node 1 with 10ms network latency -> Node 0 should win
    assert best_target == "node_0"
