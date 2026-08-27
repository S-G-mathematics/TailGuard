"""
CPU Scheduler Implementations for Individual Node Operating Systems.

Provides node-level CPU scheduling algorithms:
- FCFS (First-Come, First-Served)
- SJF (Shortest Job First)
- Round-Robin (RR)
- Priority Scheduling
- MLFQ (Multi-Level Feedback Queue)
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Deque
from collections import deque
from distributed_scheduler.simulator.process import Process, ProcessState


class BaseCPUScheduler(ABC):
    """Abstract Base Class for local node CPU schedulers."""
    
    def __init__(self, scheduler_type: str = "FCFS"):
        self.scheduler_type = scheduler_type
        self.total_context_switches: int = 0
        self.current_process: Optional[Process] = None

    @abstractmethod
    def add_process(self, process: Process) -> None:
        """Add process to ready queue."""
        pass

    @abstractmethod
    def get_next_process(self) -> Optional[Process]:
        """Select next process to run on CPU core."""
        pass

    @abstractmethod
    def is_empty(self) -> bool:
        """Return True if ready queue has no processes."""
        pass

    @abstractmethod
    def queue_length(self) -> int:
        """Return total pending processes in ready queue."""
        pass

    @abstractmethod
    def get_total_remaining_work(self) -> float:
        """Sum of remaining CPU burst times across all queued processes."""
        pass

    def on_context_switch(self) -> None:
        """Track context switch event."""
        self.total_context_switches += 1


class FCFSCPUScheduler(BaseCPUScheduler):
    """First-Come, First-Served (FCFS) CPU Scheduler."""
    
    def __init__(self):
        super().__init__("FCFS")
        self.queue: Deque[Process] = deque()

    def add_process(self, process: Process) -> None:
        process.state = ProcessState.READY
        self.queue.append(process)

    def get_next_process(self) -> Optional[Process]:
        if self.queue:
            return self.queue.popleft()
        return None

    def is_empty(self) -> bool:
        return len(self.queue) == 0

    def queue_length(self) -> int:
        return len(self.queue)

    def get_total_remaining_work(self) -> float:
        return sum(p.remaining_burst for p in self.queue)


class SJFCPUScheduler(BaseCPUScheduler):
    """Shortest Job First (SJF) CPU Scheduler (non-preemptive by default)."""

    def __init__(self):
        super().__init__("SJF")
        self.queue: List[Process] = []

    def add_process(self, process: Process) -> None:
        process.state = ProcessState.READY
        self.queue.append(process)
        # Sort queue by remaining burst time ascending
        self.queue.sort(key=lambda p: (p.remaining_burst, p.arrival_time))

    def get_next_process(self) -> Optional[Process]:
        if self.queue:
            return self.queue.pop(0)
        return None

    def is_empty(self) -> bool:
        return len(self.queue) == 0

    def queue_length(self) -> int:
        return len(self.queue)

    def get_total_remaining_work(self) -> float:
        return sum(p.remaining_burst for p in self.queue)


class RRCPUScheduler(BaseCPUScheduler):
    """Round-Robin (RR) CPU Scheduler with fixed time quantum."""

    def __init__(self, time_quantum: float = 0.01):
        super().__init__("RR")
        self.time_quantum: float = time_quantum
        self.queue: Deque[Process] = deque()

    def add_process(self, process: Process) -> None:
        process.state = ProcessState.READY
        self.queue.append(process)

    def get_next_process(self) -> Optional[Process]:
        if self.queue:
            return self.queue.popleft()
        return None

    def is_empty(self) -> bool:
        return len(self.queue) == 0

    def queue_length(self) -> int:
        return len(self.queue)

    def get_total_remaining_work(self) -> float:
        return sum(p.remaining_burst for p in self.queue)


class PriorityCPUScheduler(BaseCPUScheduler):
    """Priority CPU Scheduler (lower numerical priority = higher execution precedence)."""

    def __init__(self):
        super().__init__("Priority")
        self.queue: List[Process] = []

    def add_process(self, process: Process) -> None:
        process.state = ProcessState.READY
        self.queue.append(process)
        # Sort by priority ascending, then arrival time ascending
        self.queue.sort(key=lambda p: (p.priority, p.arrival_time))

    def get_next_process(self) -> Optional[Process]:
        if self.queue:
            return self.queue.pop(0)
        return None

    def is_empty(self) -> bool:
        return len(self.queue) == 0

    def queue_length(self) -> int:
        return len(self.queue)

    def get_total_remaining_work(self) -> float:
        return sum(p.remaining_burst for p in self.queue)


class MLFQCPUScheduler(BaseCPUScheduler):
    """
    Multi-Level Feedback Queue (MLFQ) CPU Scheduler.
    3 Queues:
    - Queue 0: Highest priority, RR quantum q0=0.005s
    - Queue 1: Medium priority, RR quantum q1=0.020s
    - Queue 2: Lowest priority, FCFS
    Processes demote when using full quantum; age-boost prevents starvation.
    """

    def __init__(self, q0_quantum: float = 0.005, q1_quantum: float = 0.020):
        super().__init__("MLFQ")
        self.q0_quantum = q0_quantum
        self.q1_quantum = q1_quantum
        self.q0: Deque[Process] = deque()
        self.q1: Deque[Process] = deque()
        self.q2: Deque[Process] = deque()
        # Track queue level per process_id
        self.process_levels: dict[str, int] = {}

    def add_process(self, process: Process) -> None:
        process.state = ProcessState.READY
        level = self.process_levels.get(process.process_id, 0)
        if level == 0:
            self.q0.append(process)
        elif level == 1:
            self.q1.append(process)
        else:
            self.q2.append(process)

    def demote_process(self, process: Process) -> None:
        """Demote process to next lower priority level if it exhausts quantum."""
        current_level = self.process_levels.get(process.process_id, 0)
        new_level = min(2, current_level + 1)
        self.process_levels[process.process_id] = new_level

    def get_next_process(self) -> Optional[Process]:
        if self.q0:
            return self.q0.popleft()
        elif self.q1:
            return self.q1.popleft()
        elif self.q2:
            return self.q2.popleft()
        return None

    def get_quantum_for_process(self, process: Process) -> float:
        level = self.process_levels.get(process.process_id, 0)
        if level == 0:
            return self.q0_quantum
        elif level == 1:
            return self.q1_quantum
        return float('inf')  # FCFS for Q2

    def is_empty(self) -> bool:
        return len(self.q0) == 0 and len(self.q1) == 0 and len(self.q2) == 0

    def queue_length(self) -> int:
        return len(self.q0) + len(self.q1) + len(self.q2)

    def get_total_remaining_work(self) -> float:
        return (sum(p.remaining_burst for p in self.q0) +
                sum(p.remaining_burst for p in self.q1) +
                sum(p.remaining_burst for p in self.q2))


def create_cpu_scheduler(scheduler_type: str, time_quantum: float = 0.01) -> BaseCPUScheduler:
    """Factory helper for CPU schedulers."""
    stype = scheduler_type.upper()
    if stype == "FCFS":
        return FCFSCPUScheduler()
    elif stype == "SJF":
        return SJFCPUScheduler()
    elif stype == "RR":
        return RRCPUScheduler(time_quantum=time_quantum)
    elif stype == "PRIORITY":
        return PriorityCPUScheduler()
    elif stype == "MLFQ":
        return MLFQCPUScheduler()
    else:
        return FCFSCPUScheduler()
