"""Property-based tests for process sorting.

Feature: system-resource-monitor, Property 3: Sort order correctness
Validates: Requirements 2.2, 2.3
"""

import pytest
from hypothesis import given, strategies as st
from datetime import datetime

from sysmon.models import (
    ProcessInfo,
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)
from sysmon.process_manager import ProcessManager
from datetime import timedelta


# Import process_info_strategy
@st.composite
def process_info_strategy(draw):
    """Generate valid ProcessInfo instances."""
    pid = draw(st.integers(min_value=1, max_value=65535))
    name = draw(st.text(min_size=1, max_size=100, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))))
    parent_pid = draw(st.integers(min_value=0, max_value=65535))
    cpu_percent = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    memory_percent = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    memory_bytes = draw(st.integers(min_value=0, max_value=2**40))
    status = draw(st.sampled_from(['running', 'sleeping', 'disk-sleep', 'stopped', 'zombie', 'dead', 'idle']))
    create_time = draw(st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2030, 12, 31)))
    
    return ProcessInfo(
        pid=pid,
        name=name,
        parent_pid=parent_pid,
        cpu_percent=cpu_percent,
        memory_percent=memory_percent,
        memory_bytes=memory_bytes,
        status=status,
        create_time=create_time
    )


@st.composite
def config_strategy(draw):
    """Generate valid Config instances."""
    return Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=['cpu', 'memory'],
        process_groups={},
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )


# Feature: system-resource-monitor, Property 3: Sort order correctness
@given(
    st.lists(process_info_strategy(), min_size=0, max_size=100),
    st.sampled_from([SortField.PID, SortField.NAME, SortField.CPU, SortField.MEMORY]),
    st.booleans(),
    config_strategy()
)
def test_sort_order_correctness(processes, sort_field, descending, config):
    """
    Property 3: Sort order correctness
    
    For any list of processes and any sort field (PID, name, CPU, memory),
    the sorted result should be correctly ordered according to that field.
    
    Validates: Requirements 2.2, 2.3
    """
    manager = ProcessManager(config)
    sorted_processes = manager.sort_processes(processes, sort_field, descending)
    
    # Verify the length is preserved
    assert len(sorted_processes) == len(processes), \
        f"Sorted list length {len(sorted_processes)} does not match original {len(processes)}"
    
    # Verify all processes are present
    original_pids = sorted([p.pid for p in processes])
    sorted_pids = sorted([p.pid for p in sorted_processes])
    assert original_pids == sorted_pids, \
        "Sorted list does not contain the same processes as original"
    
    # Verify the sort order is correct
    if len(sorted_processes) <= 1:
        # Nothing to verify for empty or single-element lists
        return
    
    for i in range(len(sorted_processes) - 1):
        current = sorted_processes[i]
        next_proc = sorted_processes[i + 1]
        
        if sort_field == SortField.PID:
            if descending:
                assert current.pid >= next_proc.pid, \
                    f"PID sort descending failed: {current.pid} should be >= {next_proc.pid}"
            else:
                assert current.pid <= next_proc.pid, \
                    f"PID sort ascending failed: {current.pid} should be <= {next_proc.pid}"
        
        elif sort_field == SortField.NAME:
            if descending:
                assert current.name.lower() >= next_proc.name.lower(), \
                    f"Name sort descending failed: {current.name} should be >= {next_proc.name}"
            else:
                assert current.name.lower() <= next_proc.name.lower(), \
                    f"Name sort ascending failed: {current.name} should be <= {next_proc.name}"
        
        elif sort_field == SortField.CPU:
            if descending:
                assert current.cpu_percent >= next_proc.cpu_percent, \
                    f"CPU sort descending failed: {current.cpu_percent} should be >= {next_proc.cpu_percent}"
            else:
                assert current.cpu_percent <= next_proc.cpu_percent, \
                    f"CPU sort ascending failed: {current.cpu_percent} should be <= {next_proc.cpu_percent}"
        
        elif sort_field == SortField.MEMORY:
            if descending:
                assert current.memory_bytes >= next_proc.memory_bytes, \
                    f"Memory sort descending failed: {current.memory_bytes} should be >= {next_proc.memory_bytes}"
            else:
                assert current.memory_bytes <= next_proc.memory_bytes, \
                    f"Memory sort ascending failed: {current.memory_bytes} should be <= {next_proc.memory_bytes}"
