"""
Process & Workload Data Models for Distributed OS Scheduler Simulator.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class WorkloadType(str, Enum):
    HFT = "HFT"
    MACHINE_LEARNING = "MACHINE_LEARNING"
    CLOUD_MIXED = "CLOUD_MIXED"


class ProcessState(str, Enum):
    CREATED = "CREATED"
    TRANSIENT = "TRANSIENT"         # In transit across the network
    READY = "READY"                 # In target node's ready queue
    RUNNING = "RUNNING"             # Currently executing on CPU
    BLOCKED_MEMORY = "BLOCKED_MEMORY" # Waiting for memory allocation
    COMPLETED = "COMPLETED"         # Successfully completed execution
    FAILED_DEADLINE = "FAILED_DEADLINE" # Missed deadline


@dataclass
class Process:
    """
    Represents a process/job in the distributed computing system.
    
    Attributes:
        process_id: Unique string identifier.
        arrival_time: Simulation time when process arrived at ingress node (seconds).
        cpu_burst: Required CPU execution time (seconds).
        memory_req: Memory capacity required (MB).
        priority: Priority value (lower numerical value = higher priority).
        deadline: Absolute simulation time deadline (seconds).
        comm_size: Network migration payload size (KB).
        workload_type: Category of workload (HFT, MACHINE_LEARNING, CLOUD_MIXED).
        source_node_id: ID of the node where the process originated.
    """
    process_id: str
    arrival_time: float
    cpu_burst: float
    memory_req: float
    priority: int
    deadline: float
    comm_size: float
    workload_type: WorkloadType
    source_node_id: str

    # Dynamic lifecycle attributes
    state: ProcessState = ProcessState.CREATED
    assigned_node_id: Optional[str] = None
    remaining_burst: float = field(init=False)
    
    # Timing & Telemetry tracking
    dispatch_time: Optional[float] = None
    network_start_time: Optional[float] = None
    network_delivered_time: Optional[float] = None
    cpu_start_time: Optional[float] = None
    completion_time: Optional[float] = None
    
    # Quantitative counters
    context_switches: int = 0
    waiting_time: float = 0.0  # Time spent in ready queue
    network_delay: float = 0.0  # Time spent in network transmission
    memory_wait_time: float = 0.0 # Time spent waiting for memory allocation

    def __post_init__(self) -> None:
        self.remaining_burst = self.cpu_burst

    @property
    def total_turnaround_time(self) -> Optional[float]:
        """Calculates total end-to-end latency: completion_time - arrival_time."""
        if self.completion_time is not None:
            return self.completion_time - self.arrival_time
        return None

    @property
    def response_time(self) -> Optional[float]:
        """Calculates initial response latency: cpu_start_time - arrival_time."""
        if self.cpu_start_time is not None:
            return self.cpu_start_time - self.arrival_time
        return None

    @property
    def is_deadline_met(self) -> bool:
        """Returns True if completed within deadline, False otherwise."""
        if self.completion_time is not None:
            return self.completion_time <= self.deadline
        return False
