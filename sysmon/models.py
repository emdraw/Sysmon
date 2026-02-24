"""Data models for system resource monitoring."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Dict, Optional


class AlertType(Enum):
    """Types of alerts that can be triggered."""
    CPU = "cpu"
    MEMORY = "memory"
    PROCESS = "process"


class Severity(Enum):
    """Alert severity levels."""
    WARNING = "warning"
    CRITICAL = "critical"


class SortField(Enum):
    """Fields by which processes can be sorted."""
    PID = "pid"
    NAME = "name"
    CPU = "cpu"
    MEMORY = "memory"


@dataclass
class MemoryInfo:
    """Memory usage information."""
    total: int  # bytes
    used: int   # bytes
    available: int  # bytes
    percent: float


@dataclass
class DiskInfo:
    """Disk usage information for a single drive."""
    device: str
    mountpoint: str
    total: int  # bytes
    used: int   # bytes
    free: int   # bytes
    percent: float


@dataclass
class NetworkStats:
    """Network usage statistics."""
    bytes_sent: int
    bytes_recv: int
    upload_rate: float  # bytes/sec
    download_rate: float  # bytes/sec


@dataclass
class ProcessInfo:
    """Information about a running process."""
    pid: int
    name: str
    parent_pid: int
    cpu_percent: float
    memory_percent: float
    memory_bytes: int
    status: str
    create_time: datetime


@dataclass
class SystemSnapshot:
    """Complete snapshot of system resources at a point in time."""
    timestamp: datetime
    cpu_usage: float
    memory_info: MemoryInfo
    disk_usage: List[DiskInfo]
    network_stats: NetworkStats


@dataclass
class AlertThresholds:
    """Configurable thresholds for triggering alerts."""
    cpu_percent: float
    memory_percent: float
    process_cpu_percent: float
    process_memory_mb: int


@dataclass
class FilterCriteria:
    """Criteria for filtering processes."""
    name_pattern: Optional[str] = None
    min_cpu_percent: Optional[float] = None
    min_memory_mb: Optional[int] = None


@dataclass
class Alert:
    """An alert triggered by threshold violation."""
    alert_type: AlertType
    message: str
    severity: Severity
    timestamp: datetime


@dataclass
class Config:
    """Application configuration."""
    refresh_interval: float  # seconds
    alert_thresholds: AlertThresholds
    visible_metrics: List[str]
    process_groups: Dict[str, List[str]]
    history_retention: timedelta
    default_sort: SortField
    default_filters: FilterCriteria
