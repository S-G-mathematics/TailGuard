"""
Network Topology & Migration Delay Simulator with Dynamic Link Bandwidth Queuing.

Uses NetworkX graph models and SimPy discrete event links to simulate:
- Propagation latency
- Dynamic link bandwidth queuing & congestion bottlenecks
- Multi-hop path routing
- Network migration payload delays
"""

import networkx as nx
import simpy
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class NetworkLink:
    """
    Models a point-to-point network link between two cluster nodes with bandwidth queuing.
    """
    def __init__(self, env: simpy.Environment, latency_ms: float, bandwidth_mbps: float):
        self.env: simpy.Environment = env
        self.latency_sec: float = latency_ms / 1000.0  # ms to seconds
        self.bandwidth_bps: float = bandwidth_mbps * 1e6 / 8.0  # Mbps to Bytes/sec
        # Link capacity resource for queuing transmission contention
        self.link_resource: simpy.Resource = simpy.Resource(env, capacity=1)

    def calculate_transfer_time(self, payload_kb: float) -> float:
        """
        Calculates propagation latency + static payload transmission time.
        """
        payload_bytes = payload_kb * 1024.0
        transmission_time = payload_bytes / self.bandwidth_bps if self.bandwidth_bps > 0 else 0.0
        return self.latency_sec + transmission_time


class NetworkSimulator:
    """
    Simulates distributed cluster network topology and traffic delays.
    """
    def __init__(self, env: simpy.Environment):
        self.env: simpy.Environment = env
        self.graph: nx.Graph = nx.Graph()
        self.links: Dict[Tuple[str, str], NetworkLink] = {}
        self.total_bytes_transferred: float = 0.0
        self.total_migrations: int = 0

    def add_node(self, node_id: str) -> None:
        """Adds a cluster node to network graph."""
        self.graph.add_node(node_id)

    def add_link(self, src: str, dst: str, latency_ms: float, bandwidth_mbps: float) -> None:
        """
        Adds or updates a bidirectional network link between src and dst.
        """
        link = NetworkLink(self.env, latency_ms, bandwidth_mbps)
        self.graph.add_edge(src, dst, link=link, latency_ms=latency_ms, bandwidth_mbps=bandwidth_mbps)
        self.links[(src, dst)] = link
        self.links[(dst, src)] = link

    def get_transmission_delay(self, src: str, dst: str, payload_kb: float) -> float:
        """
        Computes static end-to-end network transfer delay across shortest graph path.
        """
        if src == dst:
            return 0.0

        if not self.graph.has_node(src) or not self.graph.has_node(dst):
            return 0.0

        try:
            path = nx.shortest_path(self.graph, source=src, target=dst, weight='latency_ms')
        except nx.NetworkXNoPath:
            logger.error(f"No path between {src} and {dst}")
            return float('inf')

        total_delay = 0.0
        for u, v in zip(path[:-1], path[1:]):
            link: NetworkLink = self.graph[u][v]['link']
            total_delay += link.calculate_transfer_time(payload_kb)

        return total_delay

    def get_path_latency(self, src: str, dst: str) -> float:
        """Returns pure propagation latency (seconds) along shortest path."""
        if src == dst:
            return 0.0
        try:
            path = nx.shortest_path(self.graph, source=src, target=dst, weight='latency_ms')
            total_latency = 0.0
            for u, v in zip(path[:-1], path[1:]):
                total_latency += self.graph[u][v]['link'].latency_sec
            return total_latency
        except nx.NetworkXNoPath:
            return float('inf')

    def simulate_transfer(self, src: str, dst: str, payload_kb: float):
        """
        SimPy generator process modeling network transfer with link bandwidth queuing.
        """
        if src == dst:
            return

        path = nx.shortest_path(self.graph, source=src, target=dst, weight='latency_ms')
        payload_bytes = payload_kb * 1024.0
        
        self.total_bytes_transferred += payload_bytes
        self.total_migrations += 1

        for u, v in zip(path[:-1], path[1:]):
            link: NetworkLink = self.graph[u][v]['link']
            # Apply propagation delay first
            if link.latency_sec > 0:
                yield self.env.timeout(link.latency_sec)
                
            # Request link transmission resource (queues if congested)
            trans_time = payload_bytes / link.bandwidth_bps if link.bandwidth_bps > 0 else 0.0
            if trans_time > 0:
                with link.link_resource.request() as req:
                    yield req
                    yield self.env.timeout(trans_time)
