"""Property-based tests for UI functionality.

Feature: system-resource-monitor, Property 15: Sort cycling sequence
Validates: Requirements 8.4
"""

import pytest
from hypothesis import given, strategies as st, settings
from datetime import timedelta

from sysmon.models import (
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)
from sysmon.ui import TerminalUI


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


# Feature: system-resource-monitor, Property 15: Sort cycling sequence
@given(
    st.sampled_from([SortField.CPU, SortField.MEMORY, SortField.PID, SortField.NAME]),
    config_strategy()
)
@settings(max_examples=100)
def test_sort_cycling_sequence(starting_sort, config):
    """
    Property 15: Sort cycling sequence
    
    For any current sort field, cycling to the next sort option should follow
    a predictable sequence and eventually return to the starting sort field.
    
    Validates: Requirements 8.4
    """
    # Set the starting sort field
    config.default_sort = starting_sort
    ui = TerminalUI(config)
    ui.current_sort = starting_sort
    
    # The expected cycle order
    expected_cycle = [SortField.CPU, SortField.MEMORY, SortField.PID, SortField.NAME]
    
    # Track visited sort fields
    visited = [ui.current_sort]
    
    # Cycle through all sort fields
    for _ in range(len(expected_cycle)):
        next_sort = ui.cycle_sort()
        visited.append(next_sort)
    
    # Verify we cycled through exactly 4 fields (plus the starting position)
    assert len(visited) == len(expected_cycle) + 1, \
        f"Expected {len(expected_cycle) + 1} sort fields in cycle, got {len(visited)}"
    
    # Verify we returned to the starting sort field
    assert visited[-1] == starting_sort, \
        f"Cycling did not return to starting sort field. Started with {starting_sort}, ended with {visited[-1]}"
    
    # Verify the sequence follows the expected order
    start_index = expected_cycle.index(starting_sort)
    for i in range(len(expected_cycle)):
        expected_sort = expected_cycle[(start_index + i) % len(expected_cycle)]
        actual_sort = visited[i]
        assert actual_sort == expected_sort, \
            f"At position {i}, expected {expected_sort} but got {actual_sort}"
    
    # Verify no duplicates in the cycle (except start and end)
    unique_visited = set(visited[:-1])  # Exclude the last element (which should equal first)
    assert len(unique_visited) == len(expected_cycle), \
        f"Cycle should visit {len(expected_cycle)} unique sort fields, but visited {len(unique_visited)}"
    
    # Verify all expected sort fields were visited
    assert unique_visited == set(expected_cycle), \
        f"Cycle should visit all sort fields {set(expected_cycle)}, but visited {unique_visited}"
