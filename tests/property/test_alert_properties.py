"""Property-based tests for alert functionality."""

from datetime import datetime, timedelta
from hypothesis import given, strategies as st
import pytest

from sysmon.models import (
    SystemSnapshot,
    MemoryInfo,
    DiskInfo,
    NetworkStats,
    ProcessInfo,
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
    AlertType,
)
from sysmon.monitor import ResourceMonitor


# Strategies for generating test data
@st.composite
def memory_info_strategy(draw, percent=None):
    """Generate valid MemoryInfo objects."""
    total = draw(st.integers(min_value=1024*1024*1024, max_value=64*1024*1024*1024))
    
    if percent is not None:
        used = int(total * percent / 100)
    else:
        used = draw(st.integers(min_value=0, max_value=total))
    
    available = total - used
    actual_percent = (used / total) * 100
    
    return MemoryInfo(
        total=total,
        used=used,
        available=available,
        percent=actual_percent
    )


@st.composite
def network_stats_strategy(draw):
    """Generate valid NetworkStats objects."""
    return NetworkStats(
        bytes_sent=draw(st.integers(min_value=0, max_value=10**12)),
        bytes_recv=draw(st.integers(min_value=0, max_value=10**12)),
        upload_rate=draw(st.floats(min_value=0, max_value=1000*1024*1024)),
        download_rate=draw(st.floats(min_value=0, max_value=1000*1024*1024))
    )


@st.composite
def process_info_strategy(draw, cpu_percent=None, memory_mb=None):
    """Generate valid ProcessInfo objects."""
    if cpu_percent is None:
        cpu_percent = draw(st.floats(min_value=0.0, max_value=100.0))
    
    if memory_mb is None:
        memory_mb = draw(st.integers(min_value=10, max_value=4096))
    
    memory_bytes = memory_mb * 1024 * 1024
    
    return ProcessInfo(
        pid=draw(st.integers(min_value=1, max_value=65535)),
        name=draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('Lu', 'Ll')))),
        parent_pid=draw(st.integers(min_value=0, max_value=65535)),
        cpu_percent=cpu_percent,
        memory_percent=draw(st.floats(min_value=0.0, max_value=100.0)),
        memory_bytes=memory_bytes,
        status=draw(st.sampled_from(['running', 'sleeping', 'stopped'])),
        create_time=datetime.now()
    )


@st.composite
def config_with_thresholds_strategy(draw, cpu_threshold=None, memory_threshold=None, 
                                     process_cpu_threshold=None, process_memory_mb=None):
    """Generate Config with specific thresholds."""
    return Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=cpu_threshold if cpu_threshold is not None else draw(st.floats(min_value=50.0, max_value=95.0)),
            memory_percent=memory_threshold if memory_threshold is not None else draw(st.floats(min_value=50.0, max_value=95.0)),
            process_cpu_percent=process_cpu_threshold if process_cpu_threshold is not None else draw(st.floats(min_value=30.0, max_value=80.0)),
            process_memory_mb=process_memory_mb if process_memory_mb is not None else draw(st.integers(min_value=500, max_value=2000))
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )


# Feature: system-resource-monitor, Property 6: Alert triggering correctness
@given(
    cpu_threshold=st.floats(min_value=50.0, max_value=90.0),
    memory_threshold=st.floats(min_value=50.0, max_value=90.0),
    process_cpu_threshold=st.floats(min_value=30.0, max_value=80.0),
    process_memory_mb=st.integers(min_value=500, max_value=2000),
    cpu_usage=st.floats(min_value=0.0, max_value=100.0),
    memory_percent=st.floats(min_value=0.0, max_value=100.0),
    num_processes=st.integers(min_value=1, max_value=10),
    data=st.data()
)
def test_alert_triggering_correctness(cpu_threshold, memory_threshold, process_cpu_threshold,
                                      process_memory_mb, cpu_usage, memory_percent, num_processes, data):
    """
    Property 6: Alert triggering correctness
    
    For any system snapshot and alert thresholds, alerts should be generated if and only if
    the corresponding metric (CPU, memory, or process resource) exceeds its configured threshold.
    
    Validates: Requirements 4.1, 4.2, 4.3
    """
    # Create config with specific thresholds
    config = Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=cpu_threshold,
            memory_percent=memory_threshold,
            process_cpu_percent=process_cpu_threshold,
            process_memory_mb=process_memory_mb
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )
    
    monitor = ResourceMonitor(config)
    
    # Create snapshot with specific values
    snapshot = SystemSnapshot(
        timestamp=datetime.now(),
        cpu_usage=cpu_usage,
        memory_info=MemoryInfo(
            total=8*1024*1024*1024,
            used=int(8*1024*1024*1024 * memory_percent / 100),
            available=int(8*1024*1024*1024 * (100 - memory_percent) / 100),
            percent=memory_percent
        ),
        disk_usage=[],
        network_stats=NetworkStats(
            bytes_sent=1000,
            bytes_recv=2000,
            upload_rate=100.0,
            download_rate=200.0
        )
    )
    
    # Generate processes with varying resource usage
    processes = []
    for i in range(num_processes):
        # Use data.draw() to generate process values
        proc_cpu = data.draw(st.floats(min_value=0.0, max_value=100.0))
        proc_memory_mb = data.draw(st.integers(min_value=10, max_value=4096))
        
        process = ProcessInfo(
            pid=1000 + i,
            name=f"process_{i}",
            parent_pid=1,
            cpu_percent=proc_cpu,
            memory_percent=10.0,
            memory_bytes=proc_memory_mb * 1024 * 1024,
            status='running',
            create_time=datetime.now()
        )
        processes.append(process)
    
    # Check alerts
    alerts = monitor.check_alerts(snapshot, processes)
    
    # Verify CPU alert
    cpu_alert_exists = any(a.alert_type == AlertType.CPU for a in alerts)
    should_have_cpu_alert = cpu_usage >= cpu_threshold
    assert cpu_alert_exists == should_have_cpu_alert, \
        f"CPU alert mismatch: usage={cpu_usage}, threshold={cpu_threshold}, alert_exists={cpu_alert_exists}"
    
    # Verify memory alert
    memory_alert_exists = any(a.alert_type == AlertType.MEMORY for a in alerts)
    should_have_memory_alert = memory_percent >= memory_threshold
    assert memory_alert_exists == should_have_memory_alert, \
        f"Memory alert mismatch: usage={memory_percent}, threshold={memory_threshold}, alert_exists={memory_alert_exists}"
    
    # Verify process alerts
    for process in processes:
        process_alert_exists = any(
            a.alert_type == AlertType.PROCESS and f"PID {process.pid}" in a.message 
            for a in alerts
        )
        
        exceeds_cpu = process.cpu_percent >= process_cpu_threshold
        exceeds_memory = (process.memory_bytes / (1024 * 1024)) >= process_memory_mb
        should_have_process_alert = exceeds_cpu or exceeds_memory
        
        assert process_alert_exists == should_have_process_alert, \
            f"Process {process.pid} alert mismatch: cpu={process.cpu_percent}, mem={process.memory_bytes/(1024*1024)}MB, " \
            f"thresholds=({process_cpu_threshold}, {process_memory_mb}MB), alert_exists={process_alert_exists}"


# Feature: system-resource-monitor, Property 7: Alert resolution
@given(
    cpu_threshold=st.floats(min_value=50.0, max_value=90.0),
    memory_threshold=st.floats(min_value=50.0, max_value=90.0),
    high_cpu=st.floats(min_value=91.0, max_value=100.0),
    low_cpu=st.floats(min_value=0.0, max_value=49.0),
    high_memory=st.floats(min_value=91.0, max_value=100.0),
    low_memory=st.floats(min_value=0.0, max_value=49.0)
)
def test_alert_resolution(cpu_threshold, memory_threshold, high_cpu, low_cpu, high_memory, low_memory):
    """
    Property 7: Alert resolution
    
    For any system with active alerts, when the metric values drop below their thresholds,
    the corresponding alerts should be cleared.
    
    Validates: Requirements 4.4
    """
    # Create config
    config = Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=cpu_threshold,
            memory_percent=memory_threshold,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )
    
    monitor = ResourceMonitor(config)
    
    # First, create a snapshot that triggers alerts
    high_snapshot = SystemSnapshot(
        timestamp=datetime.now(),
        cpu_usage=high_cpu,
        memory_info=MemoryInfo(
            total=8*1024*1024*1024,
            used=int(8*1024*1024*1024 * high_memory / 100),
            available=int(8*1024*1024*1024 * (100 - high_memory) / 100),
            percent=high_memory
        ),
        disk_usage=[],
        network_stats=NetworkStats(
            bytes_sent=1000,
            bytes_recv=2000,
            upload_rate=100.0,
            download_rate=200.0
        )
    )
    
    # Trigger alerts
    alerts_high = monitor.check_alerts(high_snapshot)
    
    # Verify alerts were triggered
    assert len(alerts_high) > 0, "Should have triggered alerts with high values"
    
    # Now create a snapshot with values below thresholds
    low_snapshot = SystemSnapshot(
        timestamp=datetime.now(),
        cpu_usage=low_cpu,
        memory_info=MemoryInfo(
            total=8*1024*1024*1024,
            used=int(8*1024*1024*1024 * low_memory / 100),
            available=int(8*1024*1024*1024 * (100 - low_memory) / 100),
            percent=low_memory
        ),
        disk_usage=[],
        network_stats=NetworkStats(
            bytes_sent=1000,
            bytes_recv=2000,
            upload_rate=100.0,
            download_rate=200.0
        )
    )
    
    # Check alerts again with low values
    alerts_low = monitor.check_alerts(low_snapshot)
    
    # Verify no new alerts are returned (alerts should be cleared)
    assert len(alerts_low) == 0, \
        f"Should have no new alerts with low values, but got {len(alerts_low)}"
    
    # Verify that checking again still returns no alerts (alerts remain cleared)
    alerts_check = monitor.check_alerts(low_snapshot)
    assert len(alerts_check) == 0, "Alerts should remain cleared"


# Feature: system-resource-monitor, Property 18: Process group alerts
@given(
    group_cpu_threshold=st.floats(min_value=50.0, max_value=90.0),
    group_memory_mb=st.integers(min_value=1000, max_value=3000),
    num_processes_in_group=st.integers(min_value=2, max_value=5),
    data=st.data()
)
def test_process_group_alerts(group_cpu_threshold, group_memory_mb, num_processes_in_group, data):
    """
    Property 18: Process group alerts
    
    For any process group with aggregate usage exceeding configured thresholds,
    an alert should be generated for that group.
    
    Validates: Requirements 9.5
    """
    # Create config with process group
    config = Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=group_cpu_threshold,
            process_memory_mb=group_memory_mb
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={
            "test_group": ["test_.*"]  # Match processes starting with "test_"
        },
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )
    
    monitor = ResourceMonitor(config)
    
    # Create snapshot
    snapshot = SystemSnapshot(
        timestamp=datetime.now(),
        cpu_usage=50.0,
        memory_info=MemoryInfo(
            total=8*1024*1024*1024,
            used=4*1024*1024*1024,
            available=4*1024*1024*1024,
            percent=50.0
        ),
        disk_usage=[],
        network_stats=NetworkStats(
            bytes_sent=1000,
            bytes_recv=2000,
            upload_rate=100.0,
            download_rate=200.0
        )
    )
    
    # Generate processes in the group
    processes = []
    total_group_cpu = 0.0
    total_group_memory_mb = 0
    
    for i in range(num_processes_in_group):
        proc_cpu = data.draw(st.floats(min_value=5.0, max_value=40.0))
        proc_memory_mb = data.draw(st.integers(min_value=100, max_value=1000))
        
        total_group_cpu += proc_cpu
        total_group_memory_mb += proc_memory_mb
        
        process = ProcessInfo(
            pid=1000 + i,
            name=f"test_process_{i}",  # Matches the group pattern
            parent_pid=1,
            cpu_percent=proc_cpu,
            memory_percent=10.0,
            memory_bytes=proc_memory_mb * 1024 * 1024,
            status='running',
            create_time=datetime.now()
        )
        processes.append(process)
    
    # Add some processes not in the group
    for i in range(2):
        process = ProcessInfo(
            pid=2000 + i,
            name=f"other_process_{i}",  # Does not match the group pattern
            parent_pid=1,
            cpu_percent=10.0,
            memory_percent=5.0,
            memory_bytes=200 * 1024 * 1024,
            status='running',
            create_time=datetime.now()
        )
        processes.append(process)
    
    # Check alerts
    alerts = monitor.check_alerts(snapshot, processes)
    
    # Determine if group should trigger alert
    exceeds_cpu = total_group_cpu >= group_cpu_threshold
    exceeds_memory = total_group_memory_mb >= group_memory_mb
    should_have_group_alert = exceeds_cpu or exceeds_memory
    
    # Check for group alert
    group_alert_exists = any(
        a.alert_type == AlertType.PROCESS and "test_group" in a.message
        for a in alerts
    )
    
    assert group_alert_exists == should_have_group_alert, \
        f"Group alert mismatch: total_cpu={total_group_cpu}, total_memory={total_group_memory_mb}MB, " \
        f"thresholds=({group_cpu_threshold}, {group_memory_mb}MB), alert_exists={group_alert_exists}"
