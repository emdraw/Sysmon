"""Property-based tests for configuration management.

Feature: system-resource-monitor
Validates configuration persistence and validation properties.
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from hypothesis import given, strategies as st, settings
from datetime import timedelta

from sysmon.models import (
    Config,
    AlertThresholds,
    FilterCriteria,
    SortField,
)
from sysmon.config_manager import ConfigManager


# Strategies for generating valid test data
@st.composite
def alert_thresholds_strategy(draw):
    """Generate valid AlertThresholds instances."""
    return AlertThresholds(
        cpu_percent=draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)),
        memory_percent=draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)),
        process_cpu_percent=draw(st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False)),
        process_memory_mb=draw(st.integers(min_value=0, max_value=100000))
    )


@st.composite
def filter_criteria_strategy(draw):
    """Generate valid FilterCriteria instances."""
    return FilterCriteria(
        name_pattern=draw(st.one_of(st.none(), st.text(min_size=1, max_size=50))),
        min_cpu_percent=draw(st.one_of(st.none(), st.floats(min_value=0.0, max_value=100.0, allow_nan=False, allow_infinity=False))),
        min_memory_mb=draw(st.one_of(st.none(), st.integers(min_value=0, max_value=100000)))
    )


@st.composite
def process_groups_strategy(draw):
    """Generate valid process groups dictionary."""
    num_groups = draw(st.integers(min_value=0, max_value=5))
    groups = {}
    for _ in range(num_groups):
        group_name = draw(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))))
        patterns = draw(st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))), min_size=1, max_size=5))
        groups[group_name] = patterns
    return groups


@st.composite
def valid_config_strategy(draw):
    """Generate valid Config instances."""
    return Config(
        refresh_interval=draw(st.floats(min_value=0.1, max_value=60.0, allow_nan=False, allow_infinity=False)),
        alert_thresholds=draw(alert_thresholds_strategy()),
        visible_metrics=draw(st.lists(
            st.sampled_from(["cpu", "memory", "disk", "network"]),
            min_size=1,
            max_size=4,
            unique=True
        )),
        process_groups=draw(process_groups_strategy()),
        history_retention=timedelta(seconds=draw(st.integers(min_value=60, max_value=86400))),
        default_sort=draw(st.sampled_from(list(SortField))),
        default_filters=draw(filter_criteria_strategy())
    )


@st.composite
def invalid_config_strategy(draw):
    """Generate Config instances with some invalid values."""
    config = draw(valid_config_strategy())
    
    # Randomly invalidate some fields
    if draw(st.booleans()):
        config.refresh_interval = draw(st.floats(max_value=0.0, allow_nan=False, allow_infinity=False))
    
    if draw(st.booleans()):
        config.alert_thresholds.cpu_percent = draw(st.floats(min_value=100.1, max_value=200.0, allow_nan=False, allow_infinity=False))
    
    if draw(st.booleans()):
        config.alert_thresholds.memory_percent = draw(st.floats(max_value=-0.1, allow_nan=False, allow_infinity=False))
    
    if draw(st.booleans()):
        config.history_retention = timedelta(seconds=draw(st.integers(min_value=-86400, max_value=0)))
    
    return config


# Feature: system-resource-monitor, Property 8: Configuration persistence round-trip
@given(valid_config_strategy())
@settings(max_examples=100)
def test_configuration_persistence_round_trip(config: Config):
    """
    Property 8: Configuration persistence round-trip
    
    For any valid configuration object, saving it to a file and then loading
    it back should produce an equivalent configuration.
    
    Validates: Requirements 4.5, 5.3, 5.4
    """
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a ConfigManager with a custom config directory
        manager = ConfigManager()
        manager.config_dir = Path(tmpdir)
        manager.config_file = manager.config_dir / "config.json"
        
        # Save the configuration
        save_result = manager.save_config(config)
        assert save_result, "Failed to save configuration"
        
        # Load the configuration back
        loaded_config = manager.load_config()
        
        # Verify all fields match
        assert loaded_config.refresh_interval == config.refresh_interval, \
            f"refresh_interval mismatch: {loaded_config.refresh_interval} != {config.refresh_interval}"
        
        assert loaded_config.alert_thresholds.cpu_percent == config.alert_thresholds.cpu_percent
        assert loaded_config.alert_thresholds.memory_percent == config.alert_thresholds.memory_percent
        assert loaded_config.alert_thresholds.process_cpu_percent == config.alert_thresholds.process_cpu_percent
        assert loaded_config.alert_thresholds.process_memory_mb == config.alert_thresholds.process_memory_mb
        
        assert loaded_config.visible_metrics == config.visible_metrics
        assert loaded_config.process_groups == config.process_groups
        
        # Compare timedelta with some tolerance for floating point precision
        assert abs(loaded_config.history_retention.total_seconds() - config.history_retention.total_seconds()) < 0.001
        
        assert loaded_config.default_sort == config.default_sort
        
        assert loaded_config.default_filters.name_pattern == config.default_filters.name_pattern
        assert loaded_config.default_filters.min_cpu_percent == config.default_filters.min_cpu_percent
        assert loaded_config.default_filters.min_memory_mb == config.default_filters.min_memory_mb


# Feature: system-resource-monitor, Property 9: Invalid configuration fallback
@given(invalid_config_strategy())
@settings(max_examples=100)
def test_invalid_configuration_fallback(config: Config):
    """
    Property 9: Invalid configuration fallback
    
    For any configuration with invalid values (negative refresh interval,
    invalid thresholds), the system should replace invalid values with
    defaults while keeping valid values unchanged.
    
    Validates: Requirements 5.5
    """
    manager = ConfigManager()
    default_config = manager.get_default_config()
    
    # Store original values to check which ones were valid
    original_refresh = config.refresh_interval
    original_cpu_threshold = config.alert_thresholds.cpu_percent
    original_memory_threshold = config.alert_thresholds.memory_percent
    original_process_cpu = config.alert_thresholds.process_cpu_percent
    original_process_memory = config.alert_thresholds.process_memory_mb
    original_history = config.history_retention.total_seconds()
    
    # Validate the configuration
    validated_config = manager.validate_config(config)
    
    # Check that invalid refresh_interval is replaced with default
    if original_refresh <= 0:
        assert validated_config.refresh_interval == default_config.refresh_interval
    else:
        assert validated_config.refresh_interval == original_refresh
    
    # Check that invalid CPU threshold is replaced with default
    if original_cpu_threshold < 0 or original_cpu_threshold > 100:
        assert validated_config.alert_thresholds.cpu_percent == default_config.alert_thresholds.cpu_percent
    else:
        assert validated_config.alert_thresholds.cpu_percent == original_cpu_threshold
    
    # Check that invalid memory threshold is replaced with default
    if original_memory_threshold < 0 or original_memory_threshold > 100:
        assert validated_config.alert_thresholds.memory_percent == default_config.alert_thresholds.memory_percent
    else:
        assert validated_config.alert_thresholds.memory_percent == original_memory_threshold
    
    # Check that invalid process CPU threshold is replaced with default
    if original_process_cpu < 0 or original_process_cpu > 100:
        assert validated_config.alert_thresholds.process_cpu_percent == default_config.alert_thresholds.process_cpu_percent
    else:
        assert validated_config.alert_thresholds.process_cpu_percent == original_process_cpu
    
    # Check that invalid process memory is replaced with default
    if original_process_memory < 0:
        assert validated_config.alert_thresholds.process_memory_mb == default_config.alert_thresholds.process_memory_mb
    else:
        assert validated_config.alert_thresholds.process_memory_mb == original_process_memory
    
    # Check that invalid history retention is replaced with default
    if original_history <= 0:
        assert validated_config.history_retention == default_config.history_retention
    else:
        assert validated_config.history_retention.total_seconds() == original_history


# Feature: system-resource-monitor, Property 19: Process group persistence
@given(process_groups_strategy())
@settings(max_examples=100, deadline=None)
def test_process_group_persistence(process_groups: dict):
    """
    Property 19: Process group persistence
    
    For any set of process group definitions, saving them to configuration
    and loading back should produce equivalent group definitions.
    
    Validates: Requirements 9.3
    """
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a ConfigManager with a custom config directory
        manager = ConfigManager()
        manager.config_dir = Path(tmpdir)
        manager.config_file = manager.config_dir / "config.json"
        
        # Create a config with the process groups
        config = manager.get_default_config()
        config.process_groups = process_groups
        
        # Save the configuration
        save_result = manager.save_config(config)
        assert save_result, "Failed to save configuration"
        
        # Load the configuration back
        loaded_config = manager.load_config()
        
        # Verify process groups match
        assert loaded_config.process_groups == process_groups, \
            f"Process groups mismatch: {loaded_config.process_groups} != {process_groups}"
