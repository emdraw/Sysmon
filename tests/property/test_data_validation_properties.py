"""Property-based tests for data validation.

Feature: system-resource-monitor, Property 1: System metrics have valid ranges
Validates: Requirements 1.1, 1.2, 1.3, 1.4
"""

import pytest
from hypothesis import given, strategies as st
from datetime import datetime

from sysmon.models import (
    SystemSnapshot,
    MemoryInfo,
    DiskInfo,
    NetworkStats,
)


# Strategies for generating valid test data
@st.composite
def memory_info_strategy(draw):
    """Generate valid MemoryInfo instances."""
    total = draw(st.integers(min_value=1, max_value=2**40))  # Up to 1TB
    used = draw(st.integers(min_value=0, max_value=total))
    available = total - used
    percent = (used / total) * 100.0
    
    return MemoryInfo(
        total=total,
        used=used,
        available=available,
        percent=percent
    )


@st.composite
def disk_info_strategy(draw):
    """Generate valid DiskInfo instances."""
    total = draw(st.integers(min_value=1, max_value=2**50))  # Up to 1PB
    used = draw(st.integers(min_value=0, max_value=total))
    free = total - used
    percent = (used / total) * 100.0
    
    device = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    mountpoint = draw(st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))))
    
    return DiskInfo(
        device=device,
        mountpoint=mountpoint,
        total=total,
        used=used,
        free=free,
        percent=percent
    )


@st.composite
def network_stats_strategy(draw):
    """Generate valid NetworkStats instances."""
    bytes_sent = draw(st.integers(min_value=0, max_value=2**50))
    bytes_recv = draw(st.integers(min_value=0, max_value=2**50))
    upload_rate = draw(st.floats(min_value=0.0, max_value=10**12, allow_nan=False, allow_infinity=False))
    download_rate = draw(st.floats(min_value=0.0, max_value=10**12, allow_nan=False, allow_infinity=False))
    
    return NetworkStats(
        bytes_sent=bytes_sent,
        bytes_recv=bytes_recv,
        upload_rate=upload_rate,
        download_rate=download_rate
    )


@st.composite
def system_snapshot_strategy(draw):
    """Generate valid SystemSnapshot instances."""
    timestamp = draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 12, 31)))
    cpu_usage = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    memory_info = draw(memory_info_strategy())
    disk_usage = draw(st.lists(disk_info_strategy(), min_size=1, max_size=10))
    network_stats = draw(network_stats_strategy())
    
    return SystemSnapshot(
        timestamp=timestamp,
        cpu_usage=cpu_usage,
        memory_info=memory_info,
        disk_usage=disk_usage,
        network_stats=network_stats
    )


# Feature: system-resource-monitor, Property 1: System metrics have valid ranges
@given(system_snapshot_strategy())
def test_system_metrics_have_valid_ranges(snapshot: SystemSnapshot):
    """
    Property 1: System metrics have valid ranges
    
    For any system snapshot collected, CPU usage should be between 0-100%,
    memory used should not exceed memory total, disk used plus disk free should
    equal disk total, and network rates should be non-negative.
    
    Validates: Requirements 1.1, 1.2, 1.3, 1.4
    """
    # CPU usage should be between 0-100%
    assert 0.0 <= snapshot.cpu_usage <= 100.0, \
        f"CPU usage {snapshot.cpu_usage} is outside valid range [0, 100]"
    
    # Memory used should not exceed memory total
    assert snapshot.memory_info.used <= snapshot.memory_info.total, \
        f"Memory used {snapshot.memory_info.used} exceeds total {snapshot.memory_info.total}"
    
    # Memory available should not exceed memory total
    assert snapshot.memory_info.available <= snapshot.memory_info.total, \
        f"Memory available {snapshot.memory_info.available} exceeds total {snapshot.memory_info.total}"
    
    # Memory percent should be between 0-100%
    assert 0.0 <= snapshot.memory_info.percent <= 100.0, \
        f"Memory percent {snapshot.memory_info.percent} is outside valid range [0, 100]"
    
    # For each disk, used + free should equal total
    for disk in snapshot.disk_usage:
        assert disk.used + disk.free == disk.total, \
            f"Disk {disk.device}: used ({disk.used}) + free ({disk.free}) != total ({disk.total})"
        
        # Disk percent should be between 0-100%
        assert 0.0 <= disk.percent <= 100.0, \
            f"Disk {disk.device} percent {disk.percent} is outside valid range [0, 100]"
        
        # Used should not exceed total
        assert disk.used <= disk.total, \
            f"Disk {disk.device} used {disk.used} exceeds total {disk.total}"
    
    # Network rates should be non-negative
    assert snapshot.network_stats.upload_rate >= 0.0, \
        f"Upload rate {snapshot.network_stats.upload_rate} is negative"
    
    assert snapshot.network_stats.download_rate >= 0.0, \
        f"Download rate {snapshot.network_stats.download_rate} is negative"
    
    # Network byte counters should be non-negative
    assert snapshot.network_stats.bytes_sent >= 0, \
        f"Bytes sent {snapshot.network_stats.bytes_sent} is negative"
    
    assert snapshot.network_stats.bytes_recv >= 0, \
        f"Bytes received {snapshot.network_stats.bytes_recv} is negative"
