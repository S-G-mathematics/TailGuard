"""
Unit Tests for Core OS Simulator Subsystems.
"""

import pytest
import simpy
from distributed_scheduler.simulator.process import Process, ProcessState, WorkloadType
from distributed_scheduler.simulator.memory import MemoryManager
from distributed_scheduler.simulator.cpu import FCFSCPUScheduler, SJFCPUScheduler, RRCPUScheduler, MLFQCPUScheduler
from distributed_scheduler.simulator.node import Node


def test_process_lifecycle():
    p = Process(
        process_id="p1",
        arrival_time=0.0,
        cpu_burst=0.05,
        memory_req=512.0,
        priority=1,
        deadline=0.10,
        comm_size=10.0,
        workload_type=WorkloadType.HFT,
        source_node_id="node_0"
    )
    assert p.remaining_burst == 0.05
    assert p.state == ProcessState.CREATED
    
    p.cpu_start_time = 0.01
    p.completion_time = 0.06
    assert p.total_turnaround_time == 0.06
    assert p.response_time == 0.01
    assert p.is_deadline_met is True


def test_memory_manager():
    mm = MemoryManager(capacity_mb=1024.0, node_id="node_0")
    assert mm.free_mb == 1024.0
    assert mm.utilization == 0.0
    
    alloc_ok = mm.allocate("p1", 512.0)
    assert alloc_ok is True
    assert mm.used_mb == 512.0
    assert mm.free_mb == 512.0
    assert mm.utilization == 0.5
    
    # Try OOM allocation
    alloc_fail = mm.allocate("p2", 1000.0)
    assert alloc_fail is False
    assert mm.failed_allocations == 1
    
    # Release memory
    freed = mm.release("p1")
    assert freed == 512.0
    assert mm.used_mb == 0.0


def test_cpu_schedulers():
    # Test FCFS
    fcfs = FCFSCPUScheduler()
    p1 = Process("p1", 0.0, 0.05, 128.0, 1, 0.1, 5.0, WorkloadType.HFT, "node_0")
    p2 = Process("p2", 0.0, 0.02, 128.0, 1, 0.1, 5.0, WorkloadType.HFT, "node_0")
    fcfs.add_process(p1)
    fcfs.add_process(p2)
    assert fcfs.get_next_process().process_id == "p1"
    
    # Test SJF
    sjf = SJFCPUScheduler()
    sjf.add_process(p1)
    sjf.add_process(p2)
    assert sjf.get_next_process().process_id == "p2"  # p2 has smaller burst (0.02 vs 0.05)


def test_node_execution():
    env = simpy.Environment()
    node = Node(env, "node_0", num_cores=2, memory_mb=2048.0, cpu_scheduler_type="FCFS")
    p1 = Process("p1", 0.0, 0.02, 512.0, 1, 0.10, 5.0, WorkloadType.HFT, "node_0")
    
    node.submit_process(p1)
    env.run(until=0.10)
    assert p1.state == ProcessState.COMPLETED
