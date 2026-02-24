"""Property-based tests for command-line argument parsing."""

import sys
from hypothesis import given, strategies as st
from hypothesis import settings

from sysmon.cli import parse_arguments, create_config_from_args
from sysmon.models import SortField


# Strategies for generating valid command-line arguments
@st.composite
def valid_refresh_interval(draw):
    """Generate valid refresh intervals (positive floats)."""
    return draw(st.floats(min_value=0.1, max_value=60.0))


@st.composite
def valid_cpu_percent(draw):
    """Generate valid CPU percentages (0-100)."""
    return draw(st.floats(min_value=0.0, max_value=100.0))


@st.composite
def valid_memory_mb(draw):
    """Generate valid memory values in MB (positive integers)."""
    return draw(st.integers(min_value=1, max_value=100000))


@st.composite
def valid_history_minutes(draw):
    """Generate valid history retention in minutes."""
    return draw(st.integers(min_value=1, max_value=1440))  # 1 min to 24 hours


@st.composite
def valid_metrics_list(draw):
    """Generate valid metrics lists (non-empty subsets of available metrics)."""
    all_metrics = ["cpu", "memory", "disk", "network"]
    # Choose 1 to 4 metrics
    num_metrics = draw(st.integers(min_value=1, max_value=4))
    return draw(st.lists(
        st.sampled_from(all_metrics),
        min_size=num_metrics,
        max_size=num_metrics,
        unique=True
    ))


@st.composite
def valid_sort_field(draw):
    """Generate valid sort fields."""
    return draw(st.sampled_from(["pid", "name", "cpu", "memory"]))


@st.composite
def valid_name_pattern(draw):
    """Generate valid process name patterns."""
    return draw(st.text(min_size=1, max_size=50, alphabet=st.characters(
        whitelist_categories=("Lu", "Ll", "Nd"),
        whitelist_characters="-_."
    )))


# Feature: system-resource-monitor, Property 20: Command-line argument parsing
@given(
    refresh=st.one_of(st.none(), valid_refresh_interval()),
    filter_name=st.one_of(st.none(), valid_name_pattern()),
    filter_cpu=st.one_of(st.none(), valid_cpu_percent()),
    filter_memory=st.one_of(st.none(), valid_memory_mb()),
    metrics=st.one_of(st.none(), valid_metrics_list()),
    sort=st.one_of(st.none(), valid_sort_field()),
    cpu_alert=st.one_of(st.none(), valid_cpu_percent()),
    memory_alert=st.one_of(st.none(), valid_cpu_percent()),
    process_cpu_alert=st.one_of(st.none(), valid_cpu_percent()),
    process_memory_alert=st.one_of(st.none(), valid_memory_mb()),
    history_retention=st.one_of(st.none(), valid_history_minutes())
)
@settings(max_examples=100)
def test_command_line_argument_parsing(
    refresh, filter_name, filter_cpu, filter_memory, metrics, sort,
    cpu_alert, memory_alert, process_cpu_alert, process_memory_alert,
    history_retention
):
    """
    Property 20: Command-line argument parsing
    
    For any valid command-line arguments (refresh interval, filters, display options),
    the parsed configuration should correctly reflect all specified values.
    
    Validates: Requirements 11.3
    """
    # Build command-line arguments
    args = []
    
    if refresh is not None:
        args.extend(["--refresh", str(refresh)])
    
    if filter_name is not None:
        args.extend(["--filter-name", filter_name])
    
    if filter_cpu is not None:
        args.extend(["--filter-cpu", str(filter_cpu)])
    
    if filter_memory is not None:
        args.extend(["--filter-memory", str(filter_memory)])
    
    if metrics is not None:
        args.extend(["--metrics"] + metrics)
    
    if sort is not None:
        args.extend(["--sort", sort])
    
    if cpu_alert is not None:
        args.extend(["--cpu-alert", str(cpu_alert)])
    
    if memory_alert is not None:
        args.extend(["--memory-alert", str(memory_alert)])
    
    if process_cpu_alert is not None:
        args.extend(["--process-cpu-alert", str(process_cpu_alert)])
    
    if process_memory_alert is not None:
        args.extend(["--process-memory-alert", str(process_memory_alert)])
    
    if history_retention is not None:
        args.extend(["--history-retention", str(history_retention)])
    
    # Parse arguments by temporarily replacing sys.argv
    original_argv = sys.argv
    try:
        sys.argv = ["sysmon"] + args
        parsed_args = parse_arguments()
        
        # Create config from parsed arguments
        config = create_config_from_args(parsed_args)
        
        # Verify that all specified values are correctly reflected in the config
        
        # Check refresh interval
        if refresh is not None:
            assert config.refresh_interval == refresh, \
                f"Expected refresh_interval {refresh}, got {config.refresh_interval}"
        
        # Check filter criteria
        if filter_name is not None:
            assert config.default_filters.name_pattern == filter_name, \
                f"Expected name_pattern {filter_name}, got {config.default_filters.name_pattern}"
        
        if filter_cpu is not None:
            assert config.default_filters.min_cpu_percent == filter_cpu, \
                f"Expected min_cpu_percent {filter_cpu}, got {config.default_filters.min_cpu_percent}"
        
        if filter_memory is not None:
            assert config.default_filters.min_memory_mb == filter_memory, \
                f"Expected min_memory_mb {filter_memory}, got {config.default_filters.min_memory_mb}"
        
        # Check visible metrics
        if metrics is not None:
            assert config.visible_metrics == metrics, \
                f"Expected visible_metrics {metrics}, got {config.visible_metrics}"
        
        # Check sort field
        if sort is not None:
            expected_sort = SortField(sort)
            assert config.default_sort == expected_sort, \
                f"Expected default_sort {expected_sort}, got {config.default_sort}"
        
        # Check alert thresholds
        if cpu_alert is not None:
            assert config.alert_thresholds.cpu_percent == cpu_alert, \
                f"Expected cpu_percent {cpu_alert}, got {config.alert_thresholds.cpu_percent}"
        
        if memory_alert is not None:
            assert config.alert_thresholds.memory_percent == memory_alert, \
                f"Expected memory_percent {memory_alert}, got {config.alert_thresholds.memory_percent}"
        
        if process_cpu_alert is not None:
            assert config.alert_thresholds.process_cpu_percent == process_cpu_alert, \
                f"Expected process_cpu_percent {process_cpu_alert}, got {config.alert_thresholds.process_cpu_percent}"
        
        if process_memory_alert is not None:
            assert config.alert_thresholds.process_memory_mb == process_memory_alert, \
                f"Expected process_memory_mb {process_memory_alert}, got {config.alert_thresholds.process_memory_mb}"
        
        # Check history retention
        if history_retention is not None:
            expected_seconds = history_retention * 60
            actual_seconds = config.history_retention.total_seconds()
            assert actual_seconds == expected_seconds, \
                f"Expected history_retention {expected_seconds}s, got {actual_seconds}s"
        
        # Verify config is valid (all values within acceptable ranges)
        assert config.refresh_interval > 0, "refresh_interval must be positive"
        assert 0 <= config.alert_thresholds.cpu_percent <= 100, "cpu_percent must be 0-100"
        assert 0 <= config.alert_thresholds.memory_percent <= 100, "memory_percent must be 0-100"
        assert 0 <= config.alert_thresholds.process_cpu_percent <= 100, "process_cpu_percent must be 0-100"
        assert config.alert_thresholds.process_memory_mb >= 0, "process_memory_mb must be non-negative"
        assert config.history_retention.total_seconds() > 0, "history_retention must be positive"
        assert len(config.visible_metrics) > 0, "visible_metrics must not be empty"
        
    finally:
        # Restore original sys.argv
        sys.argv = original_argv
