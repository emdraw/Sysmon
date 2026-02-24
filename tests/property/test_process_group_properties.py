"""Property-based tests for process grouping.

Feature: system-resource-monitor, Property 16: Process group aggregation
Feature: system-resource-monitor, Property 17: Process group categorization
Validates: Requirements 9.1, 9.2, 9.4
"""

import pytest
from hypothesis import given, strategies as st, assume
from datetime import datetime, timedelta
import re

from sysmon.models import (
    ProcessInfo,
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)
from sysmon.process_manager import ProcessManager


# Strategy for generating valid ProcessInfo instances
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
def process_groups_strategy(draw):
    """Generate valid process group definitions."""
    # Generate 0-5 groups
    num_groups = draw(st.integers(min_value=0, max_value=5))
    groups = {}
    
    for i in range(num_groups):
        group_name = f"group_{i}"
        # Generate 1-3 simple patterns per group
        num_patterns = draw(st.integers(min_value=1, max_value=3))
        patterns = []
        for _ in range(num_patterns):
            # Generate simple alphanumeric patterns
            pattern = draw(st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))))
            patterns.append(pattern)
        groups[group_name] = patterns
    
    return groups


@st.composite
def config_with_groups_strategy(draw):
    """Generate valid Config instances with process groups."""
    process_groups = draw(process_groups_strategy())
    
    return Config(
        refresh_interval=1.0,
        alert_thresholds=AlertThresholds(
            cpu_percent=80.0,
            memory_percent=80.0,
            process_cpu_percent=50.0,
            process_memory_mb=1000
        ),
        visible_metrics=['cpu', 'memory'],
        process_groups=process_groups,
        history_retention=timedelta(hours=1),
        default_sort=SortField.CPU,
        default_filters=FilterCriteria()
    )


# Feature: system-resource-monitor, Property 16: Process group aggregation
@given(
    st.lists(process_info_strategy(), min_size=0, max_size=50),
    config_with_groups_strategy()
)
def test_process_group_aggregation(processes, config):
    """
    Property 16: Process group aggregation
    
    For any process group and list of processes, the aggregate CPU and memory usage
    should equal the sum of resources for all processes matching the group's name patterns.
    
    Validates: Requirements 9.1, 9.2
    """
    manager = ProcessManager(config)
    
    # Test each group
    for group_name, patterns in config.process_groups.items():
        # Calculate expected totals manually
        expected_cpu = 0.0
        expected_memory = 0
        
        for process in processes:
            for pattern in patterns:
                try:
                    if re.search(pattern, process.name, re.IGNORECASE):
                        expected_cpu += process.cpu_percent
                        expected_memory += process.memory_bytes
                        break  # Only count each process once per group
                except re.error:
                    # Skip invalid regex patterns
                    continue
        
        # Get actual totals from manager
        usage = manager.calculate_group_usage(group_name, processes)
        
        # Verify aggregation is correct
        assert abs(usage['cpu_percent'] - expected_cpu) < 0.01, \
            f"Group {group_name} CPU aggregation incorrect. Expected: {expected_cpu}, Got: {usage['cpu_percent']}"
        
        assert usage['memory_bytes'] == expected_memory, \
            f"Group {group_name} memory aggregation incorrect. Expected: {expected_memory}, Got: {usage['memory_bytes']}"



# Feature: system-resource-monitor, Property 17: Process group categorization
@given(
    st.lists(process_info_strategy(), min_size=0, max_size=50),
    config_with_groups_strategy()
)
def test_process_group_categorization(processes, config):
    """
    Property 17: Process group categorization
    
    For any process and defined process groups, the process should be categorized
    into all groups whose name patterns it matches.
    
    Validates: Requirements 9.4
    """
    manager = ProcessManager(config)
    
    # Categorize all processes
    categorized = manager.categorize_processes(processes)
    
    # Verify each process is in the correct groups
    for process in processes:
        for group_name, patterns in config.process_groups.items():
            should_be_in_group = False
            
            for pattern in patterns:
                try:
                    if re.search(pattern, process.name, re.IGNORECASE):
                        should_be_in_group = True
                        break
                except re.error:
                    # Skip invalid regex patterns
                    continue
            
            is_in_group = process in categorized[group_name]
            
            if should_be_in_group:
                assert is_in_group, \
                    f"Process {process.name} (PID {process.pid}) should be in group {group_name} but is not"
            else:
                # Process should not be in this group
                # Note: We don't assert it's NOT in the group because a process might match
                # multiple patterns, and we only add it once
                pass
    
    # Verify no extra processes are added to groups
    for group_name, group_processes in categorized.items():
        patterns = config.process_groups[group_name]
        
        for process in group_processes:
            # This process should match at least one pattern
            matches_pattern = False
            for pattern in patterns:
                try:
                    if re.search(pattern, process.name, re.IGNORECASE):
                        matches_pattern = True
                        break
                except re.error:
                    continue
            
            assert matches_pattern, \
                f"Process {process.name} (PID {process.pid}) is in group {group_name} but doesn't match any pattern"
