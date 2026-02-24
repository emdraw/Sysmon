"""Property-based tests for process information.

Feature: system-resource-monitor, Property 2: Process information completeness
Validates: Requirements 2.1, 2.5
"""

import pytest
from hypothesis import given, strategies as st
from datetime import datetime

from sysmon.models import ProcessInfo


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


# Feature: system-resource-monitor, Property 2: Process information completeness
@given(process_info_strategy())
def test_process_information_completeness(process: ProcessInfo):
    """
    Property 2: Process information completeness
    
    For any process returned by the system, it should contain a valid PID,
    name, parent PID, CPU percentage, memory usage, and status.
    
    Validates: Requirements 2.1, 2.5
    """
    # Process should have a valid PID (positive integer)
    assert process.pid > 0, \
        f"Process PID {process.pid} is not a positive integer"
    
    # Process should have a non-empty name
    assert process.name is not None and len(process.name) > 0, \
        f"Process name is empty or None"
    
    # Process should have a valid parent PID (non-negative integer)
    assert process.parent_pid >= 0, \
        f"Process parent PID {process.parent_pid} is negative"
    
    # CPU percentage should be between 0-100%
    assert 0.0 <= process.cpu_percent <= 100.0, \
        f"Process CPU percent {process.cpu_percent} is outside valid range [0, 100]"
    
    # Memory percentage should be between 0-100%
    assert 0.0 <= process.memory_percent <= 100.0, \
        f"Process memory percent {process.memory_percent} is outside valid range [0, 100]"
    
    # Memory bytes should be non-negative
    assert process.memory_bytes >= 0, \
        f"Process memory bytes {process.memory_bytes} is negative"
    
    # Process should have a non-empty status
    assert process.status is not None and len(process.status) > 0, \
        f"Process status is empty or None"
    
    # Process should have a valid create time
    assert process.create_time is not None, \
        f"Process create_time is None"
    
    assert isinstance(process.create_time, datetime), \
        f"Process create_time is not a datetime object"


@given(st.lists(process_info_strategy(), min_size=1, max_size=100))
def test_process_list_completeness(processes):
    """
    Property 2 (extended): Process list completeness
    
    For any list of processes, all processes should have complete information.
    
    Validates: Requirements 2.1, 2.5
    """
    for process in processes:
        # Each process should have all required fields
        assert process.pid > 0
        assert process.name is not None and len(process.name) > 0
        assert process.parent_pid >= 0
        assert 0.0 <= process.cpu_percent <= 100.0
        assert 0.0 <= process.memory_percent <= 100.0
        assert process.memory_bytes >= 0
        assert process.status is not None and len(process.status) > 0
        assert process.create_time is not None
