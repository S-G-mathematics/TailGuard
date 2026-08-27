"""
Unit Tests for Network Simulation and Graph Latencies.
"""

import pytest
import simpy
from distributed_scheduler.simulator.network import NetworkSimulator


def test_network_delay():
    env = simpy.Environment()
    net = NetworkSimulator(env)
    net.add_node("node_0")
    net.add_node("node_1")
    net.add_node("node_2")
    
    # node_0 <-> node_1 (2ms, 1000 Mbps)
    net.add_link("node_0", "node_1", latency_ms=2.0, bandwidth_mbps=1000.0)
    # node_1 <-> node_2 (5ms, 1000 Mbps)
    net.add_link("node_1", "node_2", latency_ms=5.0, bandwidth_mbps=1000.0)
    
    # Same node transfer
    assert net.get_transmission_delay("node_0", "node_0", 10.0) == 0.0
    
    # 1 hop delay
    delay_01 = net.get_transmission_delay("node_0", "node_1", 1.0)
    assert delay_01 >= 0.002  # At least 2ms propagation
    
    # Multi hop delay (2ms + 5ms = 7ms propagation)
    delay_02 = net.get_transmission_delay("node_0", "node_2", 1.0)
    assert delay_02 >= 0.007
