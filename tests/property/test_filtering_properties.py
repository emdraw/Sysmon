"""Property-based tests for process filtering.

Feature: system-resource-monitor, Property 4: Filter correctness
Feature: system-resource-monitor, Property 5: Filter clearing restores original list
Validates: Requirements 3.1, 3.2, 3.3, 3.4, 3.5
"""

import pytest
from hypothesis import given, strategies as st, assume
from datetime import datetime, timedelta

from sysmon.models import (
    ProcessInfo,
    FilterCriteria,
    Config,
    AlertThresholds,
    SortField,
)
from sysmon.process_manager import ProcessManager


# Import process_info_strategy from existing test file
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
def filter_criteria_strategy(draw):
    """Generate valid FilterCriteria instances."""
    # Generate optional filters
    has_name_filter = draw(st.booleans())
    has_cpu_filter = draw(st.booleans())
    has_memory_filter = draw(st.booleans())
    
    name_pattern = None
    if has_name_filter:
        # Generate simple patterns that are valid regex
        name_pattern = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))))
    
    min_cpu_percent = None
    if has_cpu_filter:
        min_cpu_percent = draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))
    
    min_memory_mb = None
    if has_memory_filter:
        min_memory_mb = draw(st.integers(min_value=0, max_value=10000))
    
    return FilterCriteria(
        name_pattern=name_pattern,
        min_cpu_percent=min_cpu_percent,
        min_memory_mb=min_memory_mb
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


# Feature: system-resource-monitor, Property 4: Filter correctness
@given(
    st.lists(process_info_strategy(), min_size=0, max_size=100),
    filter_criteria_strategy(),
    config_strategy()
)
def test_filter_correctness(processes, filters, config):
    """
    Property 4: Filter correctness
    
    For any list of processes and any filter criteria (name pattern, CPU threshold,
    memory threshold), all processes in the filtered result should match the specified
    criteria, and no matching processes should be excluded.
    
    Validates: Requirements 3.1, 3.2, 3.3, 3.4
    """
    manager = ProcessManager(config)
    filtered = manager.filter_processes(processes, filters)
    
    # All filtered processes should match the criteria
    for process in filtered:
        # Check name pattern filter
        if filters.name_pattern is not None and filters.name_pattern:
            import re
            pattern = re.compile(filters.name_pattern, re.IGNORECASE)
            assert pattern.search(process.name) is not None, \
                f"Process {process.name} does not match name pattern {filters.name_pattern}"
        
        # Check CPU threshold filter
        if filters.min_cpu_percent is not None:
            assert process.cpu_percent >= filters.min_cpu_percent, \
                f"Process {process.name} CPU {process.cpu_percent} is below threshold {filters.min_cpu_percent}"
        
        # Check memory threshold filter
        if filters.min_memory_mb is not None:
            min_memory_bytes = filters.min_memory_mb * 1024 * 1024
            assert process.memory_bytes >= min_memory_bytes, \
                f"Process {process.name} memory {process.memory_bytes} is below threshold {min_memory_bytes}"
    
    # No matching processes should be excluded
    for process in processes:
        matches_all_criteria = True
        
        # Check if process matches name pattern
        if filters.name_pattern is not None and filters.name_pattern:
            import re
            pattern = re.compile(filters.name_pattern, re.IGNORECASE)
            if pattern.search(process.name) is None:
                matches_all_criteria = False
        
        # Check if process meets CPU threshold
        if filters.min_cpu_percent is not None:
            if process.cpu_percent < filters.min_cpu_percent:
                matches_all_criteria = False
        
        # Check if process meets memory threshold
        if filters.min_memory_mb is not None:
            min_memory_bytes = filters.min_memory_mb * 1024 * 1024
            if process.memory_bytes < min_memory_bytes:
                matches_all_criteria = False
        
        # If process matches all criteria, it should be in filtered list
        if matches_all_criteria:
            assert process in filtered, \
                f"Process {process.name} matches all criteria but was excluded from filtered list"



# Feature: system-resource-monitor, Property 5: Filter clearing restores original list
@given(
    st.lists(process_info_strategy(), min_size=0, max_size=100),
    filter_criteria_strategy(),
    config_strategy()
)
def test_filter_clearing_restores_original_list(processes, filters, config):
    """
    Property 5: Filter clearing restores original list
    
    For any list of processes, applying filters then clearing them should return
    a list containing the same processes as the original.
    
    Validates: Requirements 3.5
    """
    manager = ProcessManager(config)
    
    # Apply filters
    filtered = manager.filter_processes(processes, filters)
    
    # Clear filters
    restored = manager.clear_filters()
    
    # Check that all processes are present with same length
    assert len(restored) == len(processes), \
        f"Cleared filter list has different length. Original: {len(processes)}, Restored: {len(restored)}"
    
    # Verify the restored list contains the same processes in the same order or at least the same content
    # We compare by creating a list of tuples to handle potential duplicates
    original_tuples = [(p.pid, p.name, p.cpu_percent, p.memory_bytes) for p in processes]
    restored_tuples = [(p.pid, p.name, p.cpu_percent, p.memory_bytes) for p in restored]
    
    assert sorted(original_tuples) == sorted(restored_tuples), \
        f"Cleared filter list does not contain the same processes as original"
