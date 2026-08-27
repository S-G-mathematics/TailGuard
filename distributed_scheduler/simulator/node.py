"""
Cluster Compute Node Implementation (Mini-Operating System Engine).

Combines:
- CPU Scheduler (FCFS, SJF, RR, Priority, MLFQ)
- Memory Manager (RAM allocation, peak tracking, pressure)
- Local Ready Queue & Execution Loop
- Resource Utilization Tracking & Delay Estimator
"""

import simpy
from typing import Optional, List
import logging

from distributed_scheduler.simulator.process import Process, ProcessState
from distributed_scheduler.simulator.memory import MemoryManager
from distributed_scheduler.simulator.cpu import BaseCPUScheduler, create_cpu_scheduler, MLFQCPUScheduler, RRCPUScheduler

logger = logging.getLogger(__name__)


class Node:
    """
    Simulates a compute node acting as a mini-operating system.
    """
    def __init__(
        self,
        env: simpy.Environment,
        node_id: str,
        num_cores: int = 4,
        memory_mb: float = 16384.0,  # 16 GB default
        cpu_scheduler_type: str = "FCFS",
        time_quantum: float = 0.01
    ):
        self.env: simpy.Environment = env
        self.node_id: str = node_id
        self.num_cores: int = num_cores
        
        # OS Subsystems
        self.memory_manager: MemoryManager = MemoryManager(capacity_mb=memory_mb, node_id=node_id)
        self.cpu_scheduler: BaseCPUScheduler = create_cpu_scheduler(cpu_scheduler_type, time_quantum=time_quantum)
        
        # Core & Execution State
        self.cpu_resource: simpy.Resource = simpy.Resource(env, capacity=num_cores)
        self.busy_cores: int = 0
        self.total_executed_jobs: int = 0
        self.total_cpu_time_busy: float = 0.0
        
        # Wait queue for processes blocked on memory
        self.memory_wait_queue: List[Process] = []

    def get_cpu_utilization(self) -> float:
        """Returns fraction of CPU capacity currently busy [0.0, 1.0]."""
        if self.num_cores == 0:
            return 0.0
        active_util = self.cpu_resource.count / float(self.num_cores)
        return min(1.0, active_util)

    def estimate_queuing_delay(self, process: Process) -> float:
        """
        Estimates expected wait time in seconds before process begins CPU execution on this node.
        
        Calculation:
        Pending ready work sum divided by total CPU core count, plus memory queuing penalty.
        """
        pending_work = self.cpu_scheduler.get_total_remaining_work()
        base_queue_delay = pending_work / float(self.num_cores) if self.num_cores > 0 else 0.0
        
        # If memory allocation would fail immediately, penalize estimate
        if process.memory_req > self.memory_manager.free_mb:
            mem_penalty = 0.050  # 50ms penalty for OOM delay
        else:
            mem_penalty = 0.0
            
        return base_queue_delay + mem_penalty

    def submit_process(self, process: Process, metrics_collector=None):
        """
        Entry point when job arrives at node over network.
        Attempt memory allocation -> if success, enqueue in CPU scheduler.
        """
        process.assigned_node_id = self.node_id
        
        # Try memory allocation
        if self.memory_manager.allocate(process.process_id, process.memory_req):
            process.state = ProcessState.READY
            self.cpu_scheduler.add_process(process)
            # Trigger process execution loop
            self.env.process(self._execute_process_lifecycle(metrics_collector))
        else:
            process.state = ProcessState.BLOCKED_MEMORY
            self.memory_wait_queue.append(process)
            logger.warning(f"Process {process.process_id} blocked on memory on Node {self.node_id}")
            if metrics_collector:
                metrics_collector.record_oom_failure(process)

    def _execute_process_lifecycle(self, metrics_collector=None):
        """
        SimPy generator process modeling core scheduling & execution.
        """
        process = self.cpu_scheduler.get_next_process()
        if process is None:
            return

        with self.cpu_resource.request() as req:
            req_start_time = self.env.now
            yield req
            
            # Process granted CPU core
            wait_duration = self.env.now - req_start_time
            process.waiting_time += wait_duration
            
            if process.cpu_start_time is None:
                process.cpu_start_time = self.env.now
                
            process.state = ProcessState.RUNNING
            
            # Determine execution slice (Quantum for RR/MLFQ, full burst for FCFS/SJF)
            if isinstance(self.cpu_scheduler, RRCPUScheduler):
                quantum = self.cpu_scheduler.time_quantum
                exec_time = min(process.remaining_burst, quantum)
            elif isinstance(self.cpu_scheduler, MLFQCPUScheduler):
                quantum = self.cpu_scheduler.get_quantum_for_process(process)
                exec_time = min(process.remaining_burst, quantum)
            else:
                exec_time = process.remaining_burst

            # Simulate CPU execution
            start_exec = self.env.now
            yield self.env.timeout(exec_time)
            exec_duration = self.env.now - start_exec
            
            process.remaining_burst -= exec_duration
            self.total_cpu_time_busy += exec_duration

            if process.remaining_burst <= 1e-6:
                # Job Completed
                process.remaining_burst = 0.0
                process.completion_time = self.env.now
                process.state = ProcessState.COMPLETED if process.is_deadline_met else ProcessState.FAILED_DEADLINE
                
                # Release RAM
                self.memory_manager.release(process.process_id)
                self.total_executed_jobs += 1
                
                if metrics_collector:
                    metrics_collector.record_process_completion(process)
                    
                # Check memory wait queue for blocked processes
                self._check_memory_wait_queue(metrics_collector)
            else:
                # Preempted or quantum expired -> context switch
                process.context_switches += 1
                self.cpu_scheduler.on_context_switch()
                
                if isinstance(self.cpu_scheduler, MLFQCPUScheduler):
                    self.cpu_scheduler.demote_process(process)
                    
                self.cpu_scheduler.add_process(process)
                self.env.process(self._execute_process_lifecycle(metrics_collector))

    def _check_memory_wait_queue(self, metrics_collector=None):
        """Unblocks processes in memory wait queue if memory became available."""
        unblocked = []
        for p in self.memory_wait_queue:
            if self.memory_manager.allocate(p.process_id, p.memory_req):
                unblocked.append(p)
                p.state = ProcessState.READY
                self.cpu_scheduler.add_process(p)
                self.env.process(self._execute_process_lifecycle(metrics_collector))
                
        for p in unblocked:
            self.memory_wait_queue.remove(p)
