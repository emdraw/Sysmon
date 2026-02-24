"""Property-based tests for resource history functionality."""

from datetime import datetime, timedelta
from hypothesis import given, strategies as st
import pytest

from sysmon.models import (
    SystemSnapshot,
    MemoryInfo,
    DiskInfo,
    NetworkStats,
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)
from sysmon.monitor import ResourceMonitor


# Strategies for generating test data
@st.composite
def memory_info_strategy(draw):
    """Generate valid MemoryInfo objects."""
    total = draw(st.integers(min_value=1024*1024*1024, max_value=64*1024*1024*1024))  # 1GB to 64GB
    used = draw(st.integers(min_value=0, max_value=total))
    available = total - used
    percent = (used / total) * 100
    
    return MemoryInfo(
        total=total,
        used=used,
        available=available,
        percent=percent
    )


@st.composite
def network_stats_strategy(draw):
    """Generate valid NetworkStats objects."""
    return NetworkStats(
        bytes_sent=draw(st.integers(min_value=0, max_value=10**12)),
        bytes_recv=draw(st.integers(min_value=0, max_value=10**12)),
        upload_rate=draw(st.floats(min_value=0, max_value=1000*1024*1024)),  # Up to 1GB/s
        download_rate=draw(st.floats(min_value=0, max_value=1000*1024*1024))
    )


@st.composite
def system_snapshot_strategy(draw, timestamp=None):
    """Generate valid SystemSnapshot objects."""
    if timestamp is None:
        timestamp = draw(st.datetimes(
            min_value=datetime(2020, 1, 1),
            max_value=datetime(2030, 12, 31)
        ))
    
    return SystemSnapshot(
        timestamp=timestamp,
        cpu_usage=draw(st.floats(min_value=0.0, max_value=100.0)),
        memory_info=draw(memory_info_strategy()),
        disk_usage=[],  # Simplified for testing
        network_stats=draw(network_stats_strategy())
    )


@st.composite
def config_strategy(draw):
    """Generate valid Config objects."""
    return Config(
        refresh_interval=draw(st.floats(min_value=0.1, max_value=10.0)),
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )


# Feature: system-resource-monitor, Property 11: History data collection
@given(
    config=config_strategy(),
    snapshots=st.lists(system_snapshot_strategy(), min_size=1, max_size=50)
)
def test_history_data_collection(config, snapshots):
    """
    Property 11: History data collection
    
    For any sequence of system snapshots added to history, retrieving the history
    should return all snapshots in chronological order.
    
    Validates: Requirements 6.1, 6.3
    """
    monitor = ResourceMonitor(config)
    
    # Sort snapshots by timestamp to ensure chronological order
    sorted_snapshots = sorted(snapshots, key=lambda s: s.timestamp)
    
    # Add all snapshots to history
    for snapshot in sorted_snapshots:
        monitor.add_to_history(snapshot)
    
    # Retrieve history
    retrieved_history = monitor.get_history()
    
    # Verify all snapshots are present in chronological order
    assert len(retrieved_history) == len(sorted_snapshots), \
        "History should contain all added snapshots"
    
    for i, (retrieved, original) in enumerate(zip(retrieved_history, sorted_snapshots)):
        assert retrieved.timestamp == original.timestamp, \
            f"Snapshot {i} timestamp mismatch"
        assert retrieved.cpu_usage == original.cpu_usage, \
            f"Snapshot {i} CPU usage mismatch"
        assert retrieved.memory_info.total == original.memory_info.total, \
            f"Snapshot {i} memory total mismatch"
    
    # Verify chronological order
    for i in range(len(retrieved_history) - 1):
        assert retrieved_history[i].timestamp <= retrieved_history[i + 1].timestamp, \
            "History should be in chronological order"


# Feature: system-resource-monitor, Property 12: History time window filtering
@given(
    config=config_strategy(),
    num_snapshots=st.integers(min_value=5, max_value=30),
    window_minutes=st.integers(min_value=1, max_value=60)
)
def test_history_time_window_filtering(config, num_snapshots, window_minutes):
    """
    Property 12: History time window filtering
    
    For any history and time duration, retrieving history for that duration should
    return only snapshots within the specified time window from the current time.
    
    Validates: Requirements 6.2
    """
    monitor = ResourceMonitor(config)
    
    # Use a fixed reference time for consistent testing
    reference_time = datetime.now()
    
    # Generate snapshots spread over time
    snapshots = []
    for i in range(num_snapshots):
        # Create snapshots at 1-minute intervals going backwards from reference_time
        timestamp = reference_time - timedelta(minutes=i)
        snapshot = SystemSnapshot(
            timestamp=timestamp,
            cpu_usage=float(i % 100),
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
        snapshots.append(snapshot)
    
    # Add all snapshots to history
    for snapshot in snapshots:
        monitor.add_to_history(snapshot)
    
    # Define time window
    duration = timedelta(minutes=window_minutes)
    
    # Get filtered history using the same reference time
    filtered_history = monitor.get_history(duration, reference_time=reference_time)
    
    # Calculate cutoff time
    cutoff_time = reference_time - duration
    
    # Verify all returned snapshots are within the time window
    for snapshot in filtered_history:
        assert snapshot.timestamp >= cutoff_time, \
            f"Snapshot at {snapshot.timestamp} is before cutoff {cutoff_time}"
    
    # Verify no snapshots within the window were excluded
    expected_count = sum(1 for s in snapshots if s.timestamp >= cutoff_time)
    assert len(filtered_history) == expected_count, \
        f"Expected {expected_count} snapshots in window, got {len(filtered_history)}"


# Feature: system-resource-monitor, Property 13: History retention pruning
@given(
    refresh_interval=st.floats(min_value=0.5, max_value=2.0),
    retention_minutes=st.integers(min_value=5, max_value=30),
    num_snapshots=st.integers(min_value=10, max_value=100)
)
def test_history_retention_pruning(refresh_interval, retention_minutes, num_snapshots):
    """
    Property 13: History retention pruning
    
    For any history with a configured retention period, snapshots older than the
    retention period should be automatically removed.
    
    Validates: Requirements 6.4
    """
    # Create config with specific retention period
    config = Config(
        refresh_interval=refresh_interval,
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=["cpu", "memory", "disk", "network"],
        process_groups={},
        history_retention=timedelta(minutes=retention_minutes),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )
    
    monitor = ResourceMonitor(config)
    
    # Calculate max items that should be retained
    max_items = int(config.history_retention.total_seconds() / config.refresh_interval) + 1
    
    # Generate more snapshots than the max to trigger pruning
    base_time = datetime.now()
    snapshots = []
    for i in range(num_snapshots):
        timestamp = base_time - timedelta(seconds=i * refresh_interval)
        snapshot = SystemSnapshot(
            timestamp=timestamp,
            cpu_usage=float(i % 100),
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
        snapshots.append(snapshot)
        monitor.add_to_history(snapshot)
    
    # Get all history
    history = monitor.get_history()
    
    # Verify history size is limited by maxlen
    assert len(history) <= max_items, \
        f"History size {len(history)} exceeds max {max_items}"
    
    # If we added more than max_items, verify oldest were pruned
    if num_snapshots > max_items:
        # History should be at max capacity
        assert len(history) == max_items, \
            f"History should be at max capacity {max_items}, got {len(history)}"
        
        # The oldest snapshots should have been pruned
        # The newest max_items snapshots should be present
        expected_snapshots = snapshots[:max_items]
        for expected in expected_snapshots:
            assert any(h.timestamp == expected.timestamp for h in history), \
                f"Expected snapshot at {expected.timestamp} to be in history"
        
        # The oldest snapshots should not be present
        pruned_snapshots = snapshots[max_items:]
        for pruned in pruned_snapshots:
            assert not any(h.timestamp == pruned.timestamp for h in history), \
                f"Pruned snapshot at {pruned.timestamp} should not be in history"
    else:
        # All snapshots should be present
        assert len(history) == num_snapshots, \
            f"All {num_snapshots} snapshots should be present"


# Feature: system-resource-monitor, Property 14: History export round-trip
@given(
    config=config_strategy(),
    num_snapshots=st.integers(min_value=1, max_value=20)
)
def test_history_export_round_trip(config, num_snapshots, tmp_path_factory):
    """
    Property 14: History export round-trip
    
    For any resource history, exporting to CSV and importing back should produce
    equivalent data.
    
    Validates: Requirements 6.5
    """
    import csv
    from pathlib import Path
    
    monitor = ResourceMonitor(config)
    
    # Generate snapshots
    base_time = datetime.now()
    original_snapshots = []
    for i in range(num_snapshots):
        timestamp = base_time - timedelta(minutes=i)
        snapshot = SystemSnapshot(
            timestamp=timestamp,
            cpu_usage=float(i % 100),
            memory_info=MemoryInfo(
                total=8*1024*1024*1024,
                used=4*1024*1024*1024,
                available=4*1024*1024*1024,
                percent=50.0
            ),
            disk_usage=[],
            network_stats=NetworkStats(
                bytes_sent=1000 + i,
                bytes_recv=2000 + i,
                upload_rate=100.0 + i,
                download_rate=200.0 + i
            )
        )
        original_snapshots.append(snapshot)
        monitor.add_to_history(snapshot)
    
    # Export to CSV
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        csv_path = f.name
    
    try:
        success = monitor.export_history(csv_path)
        assert success, "Export should succeed"
        
        # Read back from CSV
        imported_data = []
        with open(csv_path, 'r') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                imported_data.append(row)
        
        # Verify data integrity
        assert len(imported_data) == num_snapshots, \
            f"Expected {num_snapshots} rows, got {len(imported_data)}"
        
        # Verify each snapshot's data
        for i, (original, imported) in enumerate(zip(monitor.get_history(), imported_data)):
            # Compare timestamps (allowing for ISO format conversion)
            assert original.timestamp.isoformat() == imported['timestamp'], \
                f"Snapshot {i} timestamp mismatch"
            
            # Compare CPU usage
            assert abs(original.cpu_usage - float(imported['cpu_usage'])) < 0.01, \
                f"Snapshot {i} CPU usage mismatch"
            
            # Compare memory info
            assert original.memory_info.total == int(imported['memory_total']), \
                f"Snapshot {i} memory total mismatch"
            assert original.memory_info.used == int(imported['memory_used']), \
                f"Snapshot {i} memory used mismatch"
            
            # Compare network stats
            assert original.network_stats.bytes_sent == int(imported['network_bytes_sent']), \
                f"Snapshot {i} network bytes sent mismatch"
            assert original.network_stats.bytes_recv == int(imported['network_bytes_recv']), \
                f"Snapshot {i} network bytes recv mismatch"
    
    finally:
        # Clean up
        import os
        if os.path.exists(csv_path):
            os.remove(csv_path)


# Feature: system-resource-monitor, Property 10: Visible metrics filtering
@given(
    visible_metrics=st.lists(
        st.sampled_from(['cpu', 'memory', 'disk', 'network']),
        min_size=1,
        max_size=4,
        unique=True
    )
)
def test_visible_metrics_filtering(visible_metrics):
    """
    Property 10: Visible metrics filtering
    
    For any configuration specifying visible metrics, the system should include
    only the specified metric categories in the output.
    
    Validates: Requirements 5.2
    """
    # Create config with specific visible metrics
    config = Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=visible_metrics,
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )
    
    monitor = ResourceMonitor(config)
    
    # Create a full snapshot
    original_snapshot = SystemSnapshot(
        timestamp=datetime.now(),
        cpu_usage=75.0,
        memory_info=MemoryInfo(
            total=8*1024*1024*1024,
            used=4*1024*1024*1024,
            available=4*1024*1024*1024,
            percent=50.0
        ),
        disk_usage=[
            DiskInfo(
                device='/dev/sda1',
                mountpoint='/',
                total=500*1024*1024*1024,
                used=250*1024*1024*1024,
                free=250*1024*1024*1024,
                percent=50.0
            )
        ],
        network_stats=NetworkStats(
            bytes_sent=1000,
            bytes_recv=2000,
            upload_rate=100.0,
            download_rate=200.0
        )
    )
    
    # Get filtered snapshot
    filtered = monitor.get_filtered_snapshot(original_snapshot)
    
    # Verify CPU metric
    if 'cpu' in visible_metrics:
        assert filtered.cpu_usage == original_snapshot.cpu_usage, \
            "CPU should be included when in visible_metrics"
    else:
        assert filtered.cpu_usage == 0.0, \
            "CPU should be zeroed when not in visible_metrics"
    
    # Verify memory metric
    if 'memory' in visible_metrics:
        assert filtered.memory_info is not None, \
            "Memory should be included when in visible_metrics"
        assert filtered.memory_info.total == original_snapshot.memory_info.total, \
            "Memory data should match original"
    else:
        assert filtered.memory_info is None, \
            "Memory should be None when not in visible_metrics"
    
    # Verify disk metric
    if 'disk' in visible_metrics:
        assert len(filtered.disk_usage) == len(original_snapshot.disk_usage), \
            "Disk should be included when in visible_metrics"
    else:
        assert len(filtered.disk_usage) == 0, \
            "Disk should be empty when not in visible_metrics"
    
    # Verify network metric
    if 'network' in visible_metrics:
        assert filtered.network_stats is not None, \
            "Network should be included when in visible_metrics"
        assert filtered.network_stats.bytes_sent == original_snapshot.network_stats.bytes_sent, \
            "Network data should match original"
    else:
        assert filtered.network_stats is None, \
            "Network should be None when not in visible_metrics"
